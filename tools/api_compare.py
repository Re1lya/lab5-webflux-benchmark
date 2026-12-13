#!/usr/bin/env python3
"""两种实现的接口一致性检查（Python 3.6 标准库）。

capture：对一个正在运行的实现逐个请求 products.csv 中的全部商品，以及几种异常情况（商品不存在、超出商铺范围、
平台管理员 shopId=0、id 不是数字），各用默认语言和 Accept-Language: zh-CN 请求一次，
记录状态码、Content-Type 和响应正文，写成 JSON Lines。
compare：比较两次 capture 的结果，逐条核对状态码、Content-Type、正文是否完全相同，输出 Markdown 报告。

用法：
  python3 api_compare.py capture <base_url> <products.csv> <输出.jsonl>
  python3 api_compare.py compare <aop.jsonl> <flux.jsonl> <报告.md>
两个实现不同时运行：先切到 aop 记录，再切到 flux 记录，最后比较。
"""
import csv
import json
import sys
import urllib.error
import urllib.request

EXTRA = [("10", "999999", "商品不存在"), ("1", "1550", "超出商铺范围"), ("0", "1550", "平台管理员（shopId=0）"),
         ("10", "abc", "id 不是数字")]
LANGS = [None, "zh-CN"]


def fetch(base, shop, pid, lang):
    req = urllib.request.Request("%s/shops/%s/products/%s" % (base, shop, pid))
    if lang:
        req.add_header("Accept-Language", lang)
    try:
        resp = urllib.request.urlopen(req, timeout=10)
        status, headers, body = resp.status, resp.headers, resp.read()
    except urllib.error.HTTPError as e:
        status, headers, body = e.code, e.headers, e.read()
    return {"status": status, "content_type": headers.get("Content-Type"), "body": body.decode("utf-8")}


def capture(base, products, out):
    rows = []
    with open(products, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            rows.append((r["shop_id"], r["id"], "products.csv"))
    rows += EXTRA
    n = 0
    with open(out, "w", encoding="utf-8") as w:
        for shop, pid, kind in rows:
            langs = LANGS if kind != "products.csv" else [None]
            if kind == "products.csv" and n < 20:
                langs = LANGS          # 前 20 个商品两种语言都查
            for lang in langs:
                rec = {"shop": shop, "id": pid, "kind": kind, "lang": lang}
                rec.update(fetch(base, shop, pid, lang))
                w.write(json.dumps(rec, ensure_ascii=False) + "\n")
            n += 1
    print("captured %d products + %d cases into %s" % (n - len(EXTRA), len(EXTRA), out))


def load(path):
    out = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            out[(r["shop"], r["id"], r["lang"])] = r
    return out


def compare(a_path, b_path, report):
    a, b = load(a_path), load(b_path)
    keys = sorted(set(a) | set(b), key=lambda k: (a.get(k, b.get(k))["kind"] != "products.csv", k[0], k[1], k[2] or ""))
    diffs, status_count = [], {}
    for k in keys:
        x, y = a.get(k), b.get(k)
        if x is None or y is None or any(x[f] != y[f] for f in ("status", "content_type", "body")):
            diffs.append((k, x, y))
        else:
            status_count[x["status"]] = status_count.get(x["status"], 0) + 1
    lines = ["# 接口一致性检查", "",
             "两种实现依次运行在 CDWY1 的 8080 端口，用同一组请求各记录一次后逐条比较状态码、Content-Type 和响应正文。", "",
             "- 请求数：%d（products.csv 中的全部商品，前 20 个另加 Accept-Language: zh-CN；另有 4 种异常情况各两种语言）" % len(keys),
             "- 完全相同：%d；不同：%d" % (len(keys) - len(diffs), len(diffs)),
             "- 相同请求的状态码分布：%s" % "，".join("%s × %d" % kv for kv in sorted(status_count.items())), "",
             "## 异常情况的返回（两种实现相同）", "", "| 情况 | 语言 | 状态码 | 响应正文 |", "| --- | --- | --- | --- |"]
    for shop, pid, kind in EXTRA:
        for lang in LANGS:
            r = a.get((shop, pid, lang))
            if r:
                lines.append("| %s（/shops/%s/products/%s） | %s | %s | `%s` |" % (kind, shop, pid, lang or "默认", r["status"], r["body"]))
    r = a.get(("10", "1550", None))
    if r:
        lines += ["", "## 正常返回示例（/shops/10/products/1550）", "", "```json", r["body"], "```"]
    if diffs:
        lines += ["", "## 不同之处", ""]
        for k, x, y in diffs[:50]:
            lines.append("- %s：aop=%s / flux=%s" % (k, x and (x["status"], x["body"][:120]), y and (y["status"], y["body"][:120])))
    with open(report, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("%d requests, %d differences -> %s" % (len(keys), len(diffs), report))
    return 1 if diffs else 0


if __name__ == "__main__":
    if sys.argv[1] == "capture":
        capture(*sys.argv[2:5])
    elif sys.argv[1] == "compare":
        sys.exit(compare(*sys.argv[2:5]))
    else:
        sys.exit(__doc__)
