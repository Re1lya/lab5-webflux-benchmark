#!/usr/bin/env python3
"""实验五图表：两轮测试的吞吐量与响应时间、资源使用随线程数的变化，以及最高线程数下的 CPU 曲线。

用法：python3 tools/make_charts.py results/统计与图表
需要同目录下的 jtl-summary-r1.csv、jtl-summary-r2.csv、prom-summary-r1.csv、prom-summary-r2.csv，
以及 results/r1/*/monitor.json（tools/analyze_prom.py 生成）。
"""
import argparse
import csv
import json
import os
from collections import defaultdict

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

SURFACE = "#fcfcfb"; INK = "#0b0b0b"; INK2 = "#52514e"; MUTED = "#898781"; GRID = "#e1e0d9"; AXIS = "#c3c2b7"
# 已用 validate_palette.js 校验（--pairs all 通过）；青绿色对比度不足 3:1，因此所有柱都标数值、报告另附表格
SERIES = {"aop": "#2a78d6", "flux": "#eb6834"}
LABEL = {"aop": "Spring MVC + JPA（productdemoaop）", "flux": "Spring WebFlux + R2DBC（productdemoflux）"}
SHORT = {"aop": "MVC + JPA", "flux": "WebFlux + R2DBC"}

plt.rcParams.update({
    "font.family": ["PingFang SC", "Hiragino Sans GB", "Arial Unicode MS"], "font.size": 10,
    "axes.facecolor": SURFACE, "figure.facecolor": SURFACE, "savefig.facecolor": SURFACE,
    "axes.edgecolor": AXIS, "axes.linewidth": 0.8, "axes.labelcolor": INK2,
    "xtick.color": MUTED, "ytick.color": MUTED, "xtick.labelcolor": INK2, "ytick.labelcolor": INK2,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "axes.grid.axis": "y", "grid.color": GRID, "grid.linewidth": 0.8, "grid.linestyle": "-",
    "legend.frameon": False, "axes.titlesize": 11, "axes.titleweight": "bold", "axes.titlecolor": INK,
    "axes.titlepad": 10,
})


def rows(path):
    return list(csv.DictReader(open(path, encoding="utf-8"))) if os.path.exists(path) else []


def save(fig, out_dir, name):
    os.makedirs(out_dir, exist_ok=True)
    fig.savefig(os.path.join(out_dir, name), dpi=200, bbox_inches="tight", pad_inches=0.15)
    plt.close(fig)
    print("wrote", name)


def legend_top(fig, axes_with_handles, ncol=3, y=1.06):
    handles, labels = [], []
    for ax in axes_with_handles:
        for h, l in zip(*ax.get_legend_handles_labels()):
            if l not in labels:
                handles.append(h)
                labels.append(l)
    fig.legend(handles, labels, loc="upper center", ncol=ncol, bbox_to_anchor=(0.5, y), fontsize=9.5, labelcolor=INK)


IMPLS = ("aop", "flux")
ROUNDS = ("r1", "r2")


def by_level(stats, kind):
    """{(impl, threads): [两轮的行]}"""
    out = defaultdict(list)
    for r in ROUNDS:
        for row in rows(os.path.join(stats, "%s-summary-%s.csv" % (kind, r))):
            out[(row["impl"], int(row["threads"]))].append(row)
    return out


def level_panel(ax, data, key, title, unit, fmt="{:,.0f}", scale=1.0):
    levels = sorted({t for _, t in data})
    xs = list(range(len(levels)))
    for impl in IMPLS:
        means, lo, hi = [], [], []
        for t in levels:
            vals = [float(r[key]) * scale for r in data.get((impl, t), []) if r.get(key) not in (None, "", "nan")]
            means.append(sum(vals) / len(vals) if vals else float("nan"))
            lo.append(min(vals) if vals else float("nan"))
            hi.append(max(vals) if vals else float("nan"))
        ax.fill_between(xs, lo, hi, color=SERIES[impl], alpha=0.15, lw=0)
        ax.plot(xs, means, color=SERIES[impl], lw=2, marker="o", ms=7, mfc=SERIES[impl], mec=SURFACE, mew=1.5, label=LABEL[impl], zorder=3)
        ax.annotate(fmt.format(means[-1]), (xs[-1], means[-1]), xytext=(6, 0), textcoords="offset points", va="center",
                    fontsize=8.5, color=INK2)
    ax.set_xticks(xs)
    ax.set_xticklabels([str(t) for t in levels])
    ax.tick_params(length=0)
    ax.set_ylim(0, ax.get_ylim()[1] * 1.12)
    ax.set_title(title, loc="left", fontsize=10)
    ax.set_ylabel(unit)
    ax.set_xlabel("JMeter 线程数")


def throughput_latency(stats, out):
    data = by_level(stats, "jtl")
    if not data:
        return
    fig, axes = plt.subplots(2, 2, figsize=(11, 7.2))
    level_panel(axes[0][0], data, "steady_throughput", "吞吐量", "次/秒")
    level_panel(axes[0][1], data, "steady_avg_ms", "平均响应时间", "毫秒", "{:,.0f}")
    level_panel(axes[1][0], data, "steady_p95_ms", "P95 响应时间", "毫秒")
    level_panel(axes[1][1], data, "steady_p99_ms", "P99 响应时间", "毫秒")
    legend_top(fig, [axes[0][0]], ncol=2, y=1.03)
    fig.suptitle("吞吐量与响应时间（两轮均值，色带为两轮的范围；统计第 60～240 秒）", x=0.01, y=1.08, ha="left",
                 fontsize=13, fontweight="bold", color=INK)
    fig.tight_layout(h_pad=2.5, w_pad=3)
    save(fig, out, "throughput-latency.png")


def resources(stats, out):
    data = by_level(stats, "prom")
    if not data:
        return
    fig, axes = plt.subplots(2, 2, figsize=(11, 7.2))
    level_panel(axes[0][0], data, "CDWY1_cpu2s_avg", "应用服务器（CDWY1）CPU 使用率", "%", "{:.0f}%")
    level_panel(axes[0][1], data, "CDWY5_cpu2s_avg", "MySQL 服务器（CDWY5）CPU 使用率", "%", "{:.0f}%")
    level_panel(axes[1][0], data, "app_live_threads_avg", "应用的 JVM 线程数", "个")
    level_panel(axes[1][1], data, "app_host_cpu_ms_per_req", "每个请求消耗的应用服务器 CPU 时间", "毫秒", "{:.2f}")
    for ax in (axes[0][0], axes[0][1]):
        ax.set_ylim(0, 110)
        ax.set_yticks([0, 25, 50, 75, 100])
    legend_top(fig, [axes[0][0]], ncol=2, y=1.03)
    fig.suptitle("资源使用（CPU 为 2 秒平均在统计区间内的均值；两轮均值，色带为两轮的范围）", x=0.01, y=1.08, ha="left",
                 fontsize=13, fontweight="bold", color=INK)
    fig.tight_layout(h_pad=2.5, w_pad=3)
    save(fig, out, "resources.png")


def cpu_timeline(stats, out, threads):
    base = os.path.join(os.path.dirname(os.path.normpath(stats)), "r1")
    runs = {}
    for impl in IMPLS:
        p = os.path.join(base, "%s-t%d" % (impl, threads), "monitor.json")
        if os.path.exists(p):
            runs[impl] = json.load(open(p, encoding="utf-8"))
    if not runs:
        return
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.6), sharey=True)
    for ax, impl in zip(axes, IMPLS):
        if impl not in runs:
            ax.set_visible(False)
            continue
        mon = runs[impl]
        t0 = mon["window_utc_ms"][0]
        s0, s1 = [(x - t0) / 1000.0 for x in mon["steady_utc_ms"]]
        ax.axvspan(s0, s1, color=GRID, alpha=0.45, lw=0, zorder=0)
        ax.text((s0 + s1) / 2, 104, "统计区间", ha="center", va="bottom", fontsize=8, color=MUTED)
        labels = []
        for key, name, color, style in (("CDWY1_cpu2s_pct", "应用服务器", SERIES[impl], "-"),
                                        ("CDWY5_cpu2s_pct", "MySQL 服务器", SERIES[impl], "--"),
                                        ("CDWY3_cpu2s_pct", "压测机", MUTED, ":")):
            pts = mon["series"].get(key) or []
            if not pts:
                continue
            xs = [(p[0] - t0) / 1000.0 for p in pts]
            ys = [p[1] for p in pts]
            ax.plot(xs, ys, color=color, lw=2 if style != ":" else 1.6, ls=style, zorder=3)
            steady = [y for x, y in zip(xs, ys) if s0 <= x <= s1] or ys
            labels.append([sum(steady) / len(steady), name])
        # 标签放在统计区间均值的高度，相互靠得太近时上下推开
        labels.sort()
        for i in range(1, len(labels)):
            labels[i][0] = max(labels[i][0], labels[i - 1][0] + 9)
        for y, name in labels:
            ax.annotate(name, (s1 + 8, y), va="center", fontsize=8.5, color=INK2, annotation_clip=False)
        ax.set_ylim(0, 112)
        ax.set_yticks([0, 25, 50, 75, 100])
        ax.set_xlim(0, max(260, s1 + 20))
        ax.set_xticks([0, 60, 120, 180, 240])
        ax.set_title("%s：%d 线程" % (SHORT[impl], threads), loc="left", fontsize=10)
        ax.set_xlabel("测试开始后的秒数")
    axes[0].set_ylabel("CPU 使用率（%）")
    handles = [plt.Line2D([], [], color=INK2, lw=2, ls="-", label="应用服务器（CDWY1）"),
               plt.Line2D([], [], color=INK2, lw=2, ls="--", label="MySQL 服务器（CDWY5）"),
               plt.Line2D([], [], color=MUTED, lw=1.6, ls=":", label="压测机（CDWY3）")]
    fig.legend(handles=handles, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.06), fontsize=9.5, labelcolor=INK)
    fig.suptitle("%d 线程时各服务器的 CPU 使用率（第 1 轮，2 秒平均）" % threads, x=0.01, y=1.15, ha="left",
                 fontsize=13, fontweight="bold", color=INK)
    fig.tight_layout(w_pad=3)
    save(fig, out, "cpu-t%d.png" % threads)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("stats_dir")
    p.add_argument("--timeline", type=int, nargs="*", default=[200, 1600])
    args = p.parse_args()
    out = os.path.join(args.stats_dir, "charts")
    throughput_latency(args.stats_dir, out)
    resources(args.stats_dir, out)
    for t in args.timeline:
        cpu_timeline(args.stats_dir, out, t)


if __name__ == "__main__":
    main()
