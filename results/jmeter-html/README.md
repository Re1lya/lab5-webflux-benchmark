# JMeter HTML 报告

用 JMeter 5.6.3 自带的报告生成器（`jmeter -g`）为第 1 轮 100、400、1600 线程的两个版本生成的网页报告，共 6 份，目录为 `r1/<测试名>/`（`aop` = Spring MVC + JPA，`flux` = WebFlux + R2DBC）。

GitHub、Gitee 的网页不会直接显示这些页面：下载或克隆仓库后，用浏览器打开本目录的 `index.html`（汇总表，可点开每一份），或直接打开 `r1/<测试名>/index.html`。

## 统计口径

- 每份只包含该测试统计区间（第 60～240 秒）内开始的请求，样本数、错误数、平均与百分位响应时间与 `results/统计与图表/jtl-summary-r1.csv` 一致；吞吐量略有差别，因为 JMeter 用“第一个请求开始到最后一个请求结束”作时间跨度（本组按 180 秒计算）。
- 百分位用全部请求计算（`jmeter.reportgenerator.statistic_window=-1`）；随时间变化的曲线按 1 秒取点（`overall_granularity=1000`）。
- JTL 为了减小体积没有保存 threadName、responseMessage、sentBytes 等列。生成时只在临时副本里补上 threadName（“线程组 1-1”，活跃线程数曲线的数值来自 grpThreads）和 responseMessage（OK），原始 JTL 未改动；JTL 没有发送字节数，所以 Sent KB/sec 显示为 0。

报告中引用的截图由 `python3 tools/jmeter_html_shots.py` 生成（需要 Google Chrome）。

## 重新生成

需要 JMeter 5.6（`jmeter` 在 PATH 中）和 Python 3.6 以上，本组在 CDWY3 上运行：

```bash
python3 tools/jmeter_html.py --results results --summaries results/统计与图表 --out results/jmeter-html \
  r1/aop-t100 r1/flux-t100 r1/aop-t400 r1/flux-t400 r1/aop-t1600 r1/flux-t1600
```
