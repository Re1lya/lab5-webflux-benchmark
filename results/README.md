# 测试结果

| 目录或文件 | 内容 |
| --- | --- |
| `r1/`、`r2/` | 两轮正式测试（第 1 轮先 MVC 后 WebFlux，第 2 轮相反），每个测试一个目录：`aop-t<线程>`（Spring MVC + JPA）、`flux-t<线程>`（WebFlux + R2DBC） |
| `r*/<测试>/samples.jtl.gz` | JMeter 原始结果（CSV，含升压与降压的全部请求） |
| `r*/<测试>/params.txt`、`start.txt`、`end.txt`、`console.log` | 测试参数、开始/结束时间（UTC）、JMeter 控制台输出 |
| `r*/<测试>/monitor.json` | 该测试时段的监控时间序列（由 `tools/analyze_prom.py` 从 Prometheus 数据中截取） |
| `r*/warmups.log` | 每次切换实现后 120 秒预热的结果（不计入统计） |
| `prometheus-lab5.txt.gz` | 测试期间（2026-12-13 13:15–15:25 北京时间）Prometheus 的全部相关指标，`promtool tsdb dump` 格式 |
| `00-接口一致性/` | 两个版本对同一组 3940 个请求的返回（`*.jsonl.gz`）与逐条比较结果 `api-compare.md` |
| `jmeter-html/` | 第 1 轮 100、400、1600 线程的 JMeter HTML 报告（6 份），说明见其中的 README |
| `统计与图表/` | `jtl-summary-r*.csv/md`（吞吐量、响应时间、错误率）、`prom-summary-r*.csv`（CPU、线程、GC、连接池、MySQL）、`charts/` |

统计区间为每个测试的第 60～240 秒（升压最长 60 秒），吞吐量按 180 秒计算。

## 重新计算

需要 Python 3.6 以上和 matplotlib：

```bash
for r in r1 r2; do
  python3 tools/analyze_jtl.py results/$r --out results/统计与图表 --name $r --fixed-window 60:240
  python3 tools/analyze_prom.py results/prometheus-lab5.txt.gz results/统计与图表/jtl-summary-$r.csv results/$r --out results/统计与图表 --name $r
done
python3 tools/make_charts.py results/统计与图表
cd tools && python3 build_report.py      # 需要 python-docx 和 Google Chrome
```
