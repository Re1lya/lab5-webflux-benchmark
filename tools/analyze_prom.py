#!/usr/bin/env python3
"""实验五：把 Prometheus 导出的监控数据（deploy/scripts/prom-export.sh 生成）按每次测试的统计区间汇总。

输入：promtool tsdb dump 文本（.gz）+ analyze_jtl.py 生成的 jtl-summary-<轮次>.csv（提供每次测试的统计区间起止时间）。
输出：
  prom-summary-<轮次>.csv  每次测试一行：应用服务器（CDWY1）、MySQL 服务器（CDWY5）、压测机（CDWY3）的 CPU，
                          应用的进程 CPU、JVM 线程数、堆内存、GC 停顿、服务端每秒请求数与平均耗时，
                          R2DBC 连接池（WebFlux 版），MySQL 的运行线程数、每秒 SELECT 次数，以及每个请求消耗的 CPU 时间；
  <轮次目录>/<测试名>/monitor.json  该次测试的监控时间序列，便于画图和复核。
CPU 使用率取记录规则 node:cpu_usage_percent（老师要求的 2 秒平均，每 1 秒采集、每 2 秒计算）在统计区间内的均值与最大值。

用法：python3 tools/analyze_prom.py <dump.txt.gz> <jtl-summary.csv> <轮次目录> --out <输出目录> --name <轮次>
"""
import argparse
import csv
import gzip
import json
import os
import re
from collections import defaultdict

LABEL_RE = re.compile(r'(\w+)="((?:[^"\\]|\\.)*)"')
HOSTS = {
    "172.31.1.202:9100": "CDWY1",   # 服务器 B：两个应用（轮流运行）
    "172.31.12.156:9100": "CDWY3",  # 服务器 A：JMeter
    "172.31.13.151:9100": "CDWY5",  # 服务器 C：MySQL 8.0
}
APP_JOB = "lab5-app"
MYSQL_JOB = "lab5-mysql"
IMPL_TAG = {"aop": "mvc-jpa", "flux": "webflux-r2dbc"}
URI = "/shops/{shopId}/products/{id}"
CORES = 2  # 服务器都是 2 核


def parse_dump(path):
    series = defaultdict(list)
    with gzip.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            if not line.startswith("{"):
                continue
            close = line.rindex("}")
            labels = dict(LABEL_RE.findall(line[1:close]))
            parts = line[close + 1:].split()
            name = labels.pop("__name__")
            series[(name, tuple(sorted(labels.items())))].append((int(parts[1]), float(parts[0])))
    for pts in series.values():
        pts.sort()
    return series


def select(series, name, **match):
    out = []
    for (n, labels), pts in series.items():
        if n != name:
            continue
        d = dict(labels)
        if all((d.get(k) == v) if not v.startswith("~") else re.fullmatch(v[1:], d.get(k, "")) for k, v in match.items()):
            out.append((d, pts))
    return out


def merged(series, name, **match):
    """同一指标的所有序列合并为一组点。Mongo 驱动指标带 cluster_id 标签，服务每重启一次换一个值，会拆成多条序列。"""
    pts = []
    for _, p in select(series, name, **match):
        pts.extend(p)
    return sorted(pts)


def window(pts, t0, t1):
    return [(t, v) for t, v in pts if t0 <= t <= t1]


def increase(pts, t0, t1):
    """计数器在 [t0,t1] 内的增量（处理计数器重置）。"""
    return increase_span(pts, t0, t1)[0]


def increase_span(pts, t0, t1):
    """返回（增量，覆盖秒数）。增量只覆盖窗口内第一个到最后一个样本之间，算速率时要除以这段时长，
    不能除以整个窗口长度（否则会因 2 秒抓取间隔的边界而偏低几个百分点）。"""
    w = window(pts, t0, t1)
    inc = 0.0
    for (_, a), (_, b) in zip(w, w[1:]):
        inc += b - a if b >= a else b
    span = (w[-1][0] - w[0][0]) / 1000.0 if len(w) >= 2 else 0.0
    return inc, span


def rate(pts, t0, t1):
    inc, span = increase_span(pts, t0, t1)
    return inc / span if span > 0 else None


def gauge_stats(pts, t0, t1):
    vals = [v for _, v in window(pts, t0, t1) if v == v]  # 去掉 NaN（序列结束时的 stale 标记）
    if not vals:
        return None, None
    return sum(vals) / len(vals), max(vals)


def host_cpu(series, host, t0, t1):
    total = idle = iowait = 0.0
    for d, pts in select(series, "node_cpu_seconds_total", instance=host):
        inc = increase(pts, t0, t1)
        total += inc
        if d.get("mode") == "idle":
            idle += inc
        elif d.get("mode") == "iowait":
            iowait += inc
    if total <= 0:
        return None, None
    return round(100 * (1 - (idle + iowait) / total), 1), round(100 * iowait / total, 1)


def cpu2s(series, host, t0, t1):
    vals = [v for _, v in window(merged(series, "node:cpu_usage_percent", instance=host), t0, t1) if v == v]
    return (round(sum(vals) / len(vals), 1), round(max(vals), 1)) if vals else (None, None)


def summarize_run(series, run):
    impl, t0, t1 = run["impl"], int(run["steady_start_ms"]), int(run["steady_end_ms"])
    tag = IMPL_TAG[impl]
    row = {k: run[k] for k in ("impl", "threads")}
    row["steady_s"] = round((t1 - t0) / 1000.0, 1)
    for host, name in HOSTS.items():
        row[name + "_cpu2s_avg"], row[name + "_cpu2s_max"] = cpu2s(series, host, t0, t1)
        busy, iow = host_cpu(series, host, t0, t1)
        row[name + "_cpu_pct"], row[name + "_iowait_pct"] = busy, iow
    # 应用（只取被测实现的序列，impl 标签区分两个应用）
    avg, _ = gauge_stats(merged(series, "process_cpu_usage", job=APP_JOB, impl=tag), t0, t1)
    row["app_process_cpu_pct"] = round(100 * avg, 1) if avg is not None else None
    avg, mx = gauge_stats(merged(series, "jvm_threads_live_threads", job=APP_JOB, impl=tag), t0, t1)
    row["app_live_threads_avg"], row["app_live_threads_max"] = (round(avg), int(mx)) if avg is not None else (None, None)
    heap = defaultdict(float)
    for d, pts in select(series, "jvm_memory_used_bytes", job=APP_JOB, impl=tag, area="heap"):
        for t, v in window(pts, t0, t1):
            heap[t] += v
    row["app_heap_used_max_mb"] = round(max(heap.values()) / 2 ** 20) if heap else None
    gc = sum(increase(p, t0, t1) for _, p in select(series, "jvm_gc_pause_seconds_sum", job=APP_JOB, impl=tag))
    row["app_gc_pause_pct"] = round(100 * gc / ((t1 - t0) / 1000.0), 2)
    cnt = [(increase_span(p, t0, t1)) for _, p in select(series, "http_server_requests_seconds_count", job=APP_JOB, impl=tag, uri=URI)]
    tot = sum(increase(p, t0, t1) for _, p in select(series, "http_server_requests_seconds_sum", job=APP_JOB, impl=tag, uri=URI))
    n = sum(c for c, _ in cnt)
    span = max((s for _, s in cnt), default=0)
    row["server_tps"] = round(n / span, 1) if span else None
    row["server_avg_ms"] = round(1000 * tot / n, 2) if n else None
    avg, mx = gauge_stats(merged(series, "http_server_requests_active_seconds_count", job=APP_JOB, impl=tag, uri=URI), t0, t1)
    row["server_active_avg"], row["server_active_max"] = (round(avg, 1), int(mx)) if avg is not None else (None, None)
    for metric, key in (("r2dbc_pool_acquired_connections", "pool_acquired"), ("r2dbc_pool_pending_connections", "pool_pending")):
        avg, mx = gauge_stats(merged(series, metric, job=APP_JOB, impl=tag), t0, t1)
        row[key + "_avg"], row[key + "_max"] = (round(avg, 1), int(mx)) if avg is not None else ("", "")
    # MySQL
    avg, mx = gauge_stats(merged(series, "mysql_global_status_threads_running", job=MYSQL_JOB), t0, t1)
    row["mysql_threads_running_avg"], row["mysql_threads_running_max"] = (round(avg, 1), int(mx)) if avg is not None else (None, None)
    avg, _ = gauge_stats(merged(series, "mysql_global_status_threads_connected", job=MYSQL_JOB), t0, t1)
    row["mysql_threads_connected_avg"] = round(avg) if avg is not None else None
    sel = merged(series, "mysql_global_status_commands_total", job=MYSQL_JOB, command="select")
    q = merged(series, "mysql_global_status_questions", job=MYSQL_JOB)
    r = rate(sel, t0, t1)
    row["mysql_select_per_s"] = round(r, 1) if r is not None else None
    r = rate(q, t0, t1)
    row["mysql_questions_per_s"] = round(r, 1) if r is not None else None
    if row["server_tps"] and row["mysql_select_per_s"]:
        row["mysql_select_per_req"] = round(row["mysql_select_per_s"] / row["server_tps"], 3)
        row["mysql_questions_per_req"] = round(row["mysql_questions_per_s"] / row["server_tps"], 3)
    tps = row["server_tps"]
    if tps and row.get("CDWY1_cpu2s_avg") is not None and row.get("CDWY5_cpu2s_avg") is not None:
        row["app_host_cpu_ms_per_req"] = round(CORES * row["CDWY1_cpu2s_avg"] / 100 * 1000 / tps, 3)
        row["db_host_cpu_ms_per_req"] = round(CORES * row["CDWY5_cpu2s_avg"] / 100 * 1000 / tps, 3)
    return row


def timeseries(series, run):
    t0, t1 = int(run["start_ms"]), int(run["end_ms"])
    tag = IMPL_TAG[run["impl"]]
    out = {"window_utc_ms": [t0, t1], "steady_utc_ms": [int(run["steady_start_ms"]), int(run["steady_end_ms"])], "series": {}}
    for host, name in HOSTS.items():
        out["series"][name + "_cpu2s_pct"] = [[t, round(v, 1)] for t, v in window(merged(series, "node:cpu_usage_percent", instance=host), t0, t1) if v == v]
    for metric, key, match in (("jvm_threads_live_threads", "app_live_threads", {"job": APP_JOB, "impl": tag}),
                               ("process_cpu_usage", "app_process_cpu", {"job": APP_JOB, "impl": tag}),
                               ("r2dbc_pool_pending_connections", "pool_pending", {"job": APP_JOB, "impl": tag}),
                               ("mysql_global_status_threads_running", "mysql_threads_running", {"job": MYSQL_JOB})):
        out["series"][key] = [[t, v] for t, v in window(merged(series, metric, **match), t0, t1) if v == v]
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("dump")
    p.add_argument("jtl_summary")
    p.add_argument("round_dir")
    p.add_argument("--out", required=True)
    p.add_argument("--name", required=True)
    args = p.parse_args()
    series = parse_dump(args.dump)
    rows = []
    for run in csv.DictReader(open(args.jtl_summary, encoding="utf-8")):
        if not run["steady_start_ms"]:
            continue
        rows.append(summarize_run(series, run))
        run_dir = os.path.join(args.round_dir, "%s-t%s" % (run["impl"], run["threads"]))
        if os.path.isdir(run_dir):
            with open(os.path.join(run_dir, "monitor.json"), "w", encoding="utf-8") as f:
                json.dump(timeseries(series, run), f, ensure_ascii=False)
    fields = []
    for r in rows:
        for k in r:
            if k not in fields:
                fields.append(k)
    with open(os.path.join(args.out, "prom-summary-%s.csv" % args.name), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    print("wrote %d runs" % len(rows))


if __name__ == "__main__":
    main()
