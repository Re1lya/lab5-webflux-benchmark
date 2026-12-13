#!/usr/bin/env python3
"""生成实验五报告（Word + PDF）：Spring WebFlux + R2DBC 与 Spring MVC + JPA 商品查询性能对比。
表格和正文中的数字全部从统计结果读取。

用法：python3 tools/build_report.py
需要 results/统计与图表/ 下的 jtl-summary-{r1,r2}.csv、prom-summary-{r1,r2}.csv 和 charts/（tools/make_charts.py 生成），
results/00-接口一致性/api-compare.md。依赖：python-docx（Word）、Google Chrome（HTML 打印为 PDF），见 report_render.py。
"""
import csv
import os
import re
import shutil
import tempfile
from collections import defaultdict

from report_render import html_to_pdf, render_docx, render_html

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATS = os.path.join(REPO, "results", "统计与图表")
CHARTS = os.path.join(STATS, "charts")
OUT = os.path.join(REPO, "report")
TITLE = "Spring WebFlux + R2DBC 与 Spring MVC + JPA 商品查询性能对比实验报告"
FILE_BASE = "实验五_WebFlux与MVC商品查询性能对比实验报告"
HEADER = "JavaEE 实验报告    实验五 WebFlux + R2DBC 与 Spring MVC + JPA 查询性能测试"
AUTHORS = "温家正  姚景云  杜奕含  陈浩贤"
ROUNDS = ("r1", "r2")
IMPLS = ("aop", "flux")
NAME = {"aop": "Spring MVC + JPA", "flux": "WebFlux + R2DBC"}


def rows(kind, rnd):
    path = os.path.join(STATS, "%s-summary-%s.csv" % (kind, rnd))
    return list(csv.DictReader(open(path, encoding="utf-8")))


def num(v):
    try:
        x = float(v)
        return x if x == x else None
    except (TypeError, ValueError):
        return None


def agg(kind):
    """{(impl, threads): {列: [两轮的值]}}"""
    out = defaultdict(lambda: defaultdict(list))
    for r in ROUNDS:
        for row in rows(kind, r):
            key = (row["impl"], int(row["threads"]))
            for k, v in row.items():
                x = num(v)
                if x is not None:
                    out[key][k].append(x)
    return out


def mean(vals):
    vals = [v for v in vals if v is not None]
    return sum(vals) / len(vals) if vals else None


def n(x, d=0):
    if x is None:
        return "—"
    return ("{:,.%df}" % d).format(x) if d else "{:,}".format(int(round(x)))


def build():
    J, P = agg("jtl"), agg("prom")
    levels = sorted({t for _, t in J})
    m = lambda d, impl, t, k: mean(d.get((impl, t), {}).get(k, []))
    tps = lambda impl, t: m(J, impl, t, "steady_throughput")
    total_tests = sum(len(rows("jtl", r)) for r in ROUNDS)
    total_req = sum(int(float(row["full_samples"])) for r in ROUNDS for row in rows("jtl", r))
    total_err = sum(int(float(row["full_errors"])) for r in ROUNDS for row in rows("jtl", r))
    lo, hi = levels[0], levels[-1]
    best = {i: max(levels, key=lambda t: tps(i, t)) for i in IMPLS}
    ratio = {t: tps("flux", t) / tps("aop", t) for t in levels}
    cpu_ratio = {t: (m(P, "flux", t, "app_host_cpu_ms_per_req") / m(P, "aop", t, "app_host_cpu_ms_per_req") - 1) * 100
                 for t in levels}
    api = open(os.path.join(REPO, "results", "00-接口一致性", "api-compare.md"), encoding="utf-8").read()
    api_n = re.search(r"请求数：(\d+)", api).group(1)
    api_diff = re.search(r"不同：(\d+)", api).group(1)

    B = []
    add = B.append
    add(("title", TITLE))
    add(("author", AUTHORS))
    add(("abstract",
         "摘  要：本实验在实验三商品查询功能的基础上，保留 Spring MVC + Spring Data JPA 版本（productdemoaop）作为基线，新增 "
         "Spring WebFlux + Spring Data R2DBC 版本（productdemoflux）。两个版本连接同一个 MySQL 8.0 数据库、查询同一张 goods_product "
         "表，接口均为 GET /shops/{shopId}/products/{id}，保留相同的商铺归属校验和返回字段；部署后对 %s 个请求逐条比较，状态码、"
         "Content-Type 和响应 JSON 完全相同。两个版本依次运行在同一台应用服务器上，连接池（100）、JVM 堆、日志级别和预热时间一致。"
         "使用 JMeter 在 %s 线程下各测 240 秒（统计第 60～240 秒），共两轮、两轮顺序相反，并按课程要求用 Prometheus 每 1 秒采集、"
         "CPU 使用率取 2 秒平均。%d 次测试共处理 %s 个请求，错误数为 %d。结果显示：本环境的瓶颈是 2 核 MySQL 服务器的 CPU，"
         "两个版本的吞吐量都在 %d～%d 线程时达到最高；WebFlux 版在各线程数下吞吐量高 %.0f%%～%.0f%%，%d 线程时 P99 响应时间为 "
         "%s ms，MVC 版为 %s ms，且只用约 %s 个 JVM 线程（MVC 版最多 %s 个）。但它每个请求多消耗 %.0f%%～%.0f%% 的应用服务器 CPU，"
         "排队请求多时 GC 停顿占比升至 %s%%。吞吐量的差距一部分来自每个请求发往数据库的命令不同（MVC 版的事务控制多 3 条），"
         "不能全部归于响应式模型本身。"
         % (api_n, "、".join(str(t) for t in levels), total_tests, n(total_req), total_err,
            min(best.values()), max(best.values()), (min(ratio.values()) - 1) * 100, (max(ratio.values()) - 1) * 100, hi,
            n(m(J, "flux", hi, "steady_p99_ms")), n(m(J, "aop", hi, "steady_p99_ms")),
            n(m(P, "flux", hi, "app_live_threads_avg")), n(max(m(P, "aop", t, "app_live_threads_avg") for t in levels)),
            min(cpu_ratio.values()), max(cpu_ratio.values()), n(max(m(P, "flux", t, "app_gc_pause_pct") for t in levels), 1))))
    add(("keywords", "关键词：Spring WebFlux；Spring Data R2DBC；Spring MVC；Spring Data JPA；响应式编程；JMeter；Prometheus"))

    # 1
    add(("h1", "1 实验目的"))
    for i, t in enumerate(("掌握使用 Spring MVC 与 Spring Data JPA 实现商品查询 RESTful API 的方法。",
                           "掌握使用 Spring WebFlux 与 Spring Data R2DBC 实现同一商品查询接口的方法。",
                           "理解 Mono、Flux、事件循环、非阻塞数据库访问与响应式背压的基本概念。",
                           "掌握使用 JMeter 对两个 RESTful API 实现进行同条件性能对比的方法。",
                           "根据吞吐量、P95/P99 响应时间、错误率和资源指标解释阻塞式与响应式实现的适用边界。"), 1):
        add(("p", "（%d）%s" % (i, t)))

    # 2
    add(("h1", "2 实验环境"))
    add(("table", "表1  服务器分工与软件版本", ["指导书角色", "本组服务器", "私网地址", "本实验内容"], [
        ["A 压测", "CDWY3", "172.31.12.156", "JDK 21、JMeter 5.6.3（堆 512 MB；800 线程以上 768 MB）"],
        ["B 应用", "CDWY1", "172.31.1.202", "productdemoaop、productdemoflux 两个镜像，依次运行在 8080 端口"],
        ["C MySQL", "CDWY5", "172.31.13.151", "MySQL 8.0.46（官方镜像），实验三的商品数据；mysqld-exporter 0.17.2"],
        ["D 监控", "CDWY4", "172.31.1.19", "Prometheus 3.7.3（9091 端口），每 1 秒采集、每 2 秒计算；各节点 node-exporter（每 1 秒）"],
    ], [2.4, 2.0, 2.6, 8.5]))
    add(("p", "5 台服务器均为 2 核 CPU、约 1.8 GB 内存，Ubuntu 18.04、Docker 20.10.21，组成 Docker Swarm 集群并通过私网通信。"
               "与指导书（Ubuntu 22.04、4 GB 内存、JDK 17）相比，本组沿用实验三、四使用的服务器和 JDK 21；两个应用都在同一台服务器 B 上"
               "依次运行，测试期间另一个应用的副本数为 0，不占用 CPU、内存和连接池。集群上还运行着课程项目的服务，实验期间它们不在测试"
               "路径上；实验四的服务已缩到 0 个副本。"))
    add(("table", "表2  两个版本保持一致的配置", ["项目", "Spring MVC + JPA", "WebFlux + R2DBC"], [
        ["JVM", "-Xms256m -Xmx512m，容器内存上限 1 GB", "相同"],
        ["数据库连接池", "Druid，最大 100 个，启动时建好 100 个", "r2dbc-pool，最大 100 个，启动时建好 100 个"],
        ["请求处理线程", "Tomcat 工作线程最多 300 个（沿用实验三部署）", "Netty 事件循环线程（2 核 → 2 个）"],
        ["日志", "info 级别，不打印 SQL", "相同"],
        ["数据库", "同一个 MySQL 8.0、同一个 oomall_demo 库、只读账号 demouser", "相同"],
        ["预热", "每次切换后重新启动，100 线程预热 120 秒", "相同"],
    ], [3.0, 6.5, 6.0]))

    # 3
    add(("h1", "3 系统设计与实现"))
    add(("h2", "3.1 被测接口与数据"))
    add(("p", "被测接口是实验三的“管理员查询商品信息”：GET /shops/{shopId}/products/{id}。服务按主键查询 goods_product 表一行，"
               "然后校验商品是否属于该商铺：商品不存在返回 404（errno=4），不属于该商铺返回 403（errno=17），shopId 为 0（平台管理员）"
               "时可以查看任意商铺的商品；成功返回 200、errno=0 和商品信息（id、shopId、name、originalPrice、weight、barcode、unit、"
               "originPlace、gmtCreate 等，值为空的字段不输出）。指导书表格中写作 GET /products/{id}，实验三代码中的完整路径带商铺 id。"))
    add(("p", "数据使用实验三的导出文件：goods_product 3912 条、goods_onsale 与 goods_goods 关联表，索引与实验三相同（本接口只用到"
               "主键）。JMeter 沿用实验三的 ReadProduct.jmx 和 products.csv（3912 组 shopId 与 id，循环使用），请求头同样带 "
               "Authorization 用户令牌，断言 HTTP 200 且 errno=0。"))
    add(("h2", "3.2 两个版本的实现"))
    add(("table", "表3  两个版本各层的对应关系", ["层次", "productdemoaop（基线）", "productdemoflux"], [
        ["Web 层", "Spring MVC @RestController，返回 ReturnObject", "Spring WebFlux @RestController，返回 Mono<ResponseEntity<ReturnObject>>"],
        ["状态码与错误信息", "ControllerAspect 环绕控制器方法，按 ReturnNo 修改 HttpServletResponse 状态码、取国际化 errmsg",
         "ReturnObjectResponses 在 Mono 上做同样的映射；onErrorResume 处理 BusinessException"],
        ["用户令牌", "ControllerAspect 解析 Authorization 头", "控制器解析 Authorization 头，放入请求属性"],
        ["业务层", "ProductService.retrieveSimpleProductByID", "同名方法，返回 Mono<ProductVo>"],
        ["数据访问", "ProductDao.findSimpleProductById：JPA findById + 商铺校验", "同名方法：R2DBC findById → switchIfEmpty → flatMap 校验"],
        ["Repository", "ProductPoMapper extends Repository（Spring Data JPA）", "ProductPoMapper extends Repository（Spring Data R2DBC），Mono<ProductPo> findById"],
        ["持久化对象", "@Entity ProductPo（goods_product）", "@Table(\"goods_product\") ProductPo，字段相同"],
    ], [2.6, 6.4, 6.6]))
    add(("p", "WebFlux 版只替换 Web 层和数据访问方式：查询条件、商铺归属校验、对象复制（实验三的 CloneFactory）、返回字段、错误码"
               "和国际化提示都与基线相同。core 模块绑定了 Spring MVC 与 JPA，WebFlux 版不依赖它，所需的 ReturnObject、ReturnNo、"
               "BusinessException、JacksonUtil 等类按原包名复制到新模块中。查询链是 findById(id) → switchIfEmpty(商品不存在) → "
               "flatMap(检查商铺归属) → map(复制为 Product) → map(复制为 ProductVo) → map(包装为 ReturnObject)，整个过程不阻塞事件循环线程。"))
    add(("h2", "3.3 一致性验证"))
    add(("p", "WebFlux 版有 4 个控制器单元测试（正常、404、403、id 非数字时的 400）。部署后，两个版本依次运行，各请求一次 products.csv 中"
               "的全部商品，另加商品不存在、超出商铺范围、平台管理员、id 不是数字 4 种情况，前 20 个商品和异常情况各用默认语言与 "
               "Accept-Language: zh-CN 请求，共 %s 个请求；逐条比较状态码、Content-Type 和响应正文，不同之处为 %s 处。两者唯一可见的差别是"
               "状态行中的说明文字（Tomcat 返回“HTTP/1.1 200”，Netty 返回“HTTP/1.1 200 OK”），不影响状态码。" % (api_n, api_diff)))

    # 4
    add(("h1", "4 测试方法"))
    add(("table", "表4  测试安排", ["项目", "设置"], [
        ["线程数", "、".join(str(t) for t in levels)],
        ["每档时长", "升压 = 线程数 ÷ 20 秒（20～60 秒），持续 240 秒，统计第 60～240 秒内开始的请求"],
        ["轮次", "两轮：第 1 轮先 Spring MVC 后 WebFlux，第 2 轮先 WebFlux 后 Spring MVC"],
        ["切换与预热", "每次切换实现都重新启动应用（新容器、新 JVM），100 线程预热 120 秒，不计入结果"],
        ["间隔", "测试之间间隔 30 秒；同一实现的各档按线程数从低到高进行"],
    ], [3.0, 12.5]))
    add(("p", "吞吐量为统计区间内的样本数除以 180 秒；平均响应时间和 P95、P99 由这些请求的 elapsed 计算（最近秩法）。两轮的结果分别"
               "统计后取均值，图中色带为两轮的范围。Prometheus 记录两个应用的请求数、JVM 线程、GC、进程 CPU 和 R2DBC 连接池，各节点的 CPU、"
               "内存，以及 MySQL 的运行线程数和每秒 SELECT 次数；CPU 使用率取课程要求的记录规则 node:cpu_usage_percent（2 秒平均）在统计"
               "区间内的均值。每个请求消耗的 CPU 时间 = 2 核 × CPU 使用率 ÷ 服务端每秒请求数。压测机自检用“线程数 ÷ 吞吐量 − 平均响应时间”"
               "估计 JMeter 两次请求之间的间隙，正常时远小于 1 毫秒。"))

    # 5
    add(("h1", "5 结果与分析"))
    add(("h2", "5.1 吞吐量与响应时间"))
    rows_ = []
    for t in levels:
        for i in IMPLS:
            rows_.append([str(t), NAME[i], n(tps(i, t)), n(m(J, i, t, "steady_avg_ms"), 1), n(m(J, i, t, "steady_p50_ms")),
                          n(m(J, i, t, "steady_p95_ms")), n(m(J, i, t, "steady_p99_ms")), n(m(J, i, t, "steady_max_ms")),
                          "%.2f%%" % m(J, i, t, "steady_error_pct")])
    add(("table", "表5  吞吐量与响应时间（统计第 60～240 秒，两轮均值；单位：次/秒、毫秒）",
         ["线程", "实现", "吞吐量", "平均", "P50", "P95", "P99", "最大", "错误率"], rows_,
         [1.2, 3.6, 1.7, 1.6, 1.3, 1.3, 1.3, 1.3, 1.5]))
    add(("figure", os.path.join(CHARTS, "throughput-latency.png"), "图1  吞吐量、平均与 P95/P99 响应时间随线程数的变化", 15.4))
    r1t = {(row["impl"], int(row["threads"])): num(row["steady_throughput"]) for row in rows("jtl", "r1")}
    r2t = {(row["impl"], int(row["threads"])): num(row["steady_throughput"]) for row in rows("jtl", "r2")}
    spread = {k: abs(r1t[k] - r2t[k]) / ((r1t[k] + r2t[k]) / 2) * 100 for k in r1t}
    worst = max(spread, key=spread.get)
    each = all(rt[("flux", t)] > rt[("aop", t)] for rt in (r1t, r2t) for t in levels)
    add(("p", "（1）两个版本在全部 %d 次测试中都没有错误。按两轮均值，WebFlux 版在每个线程数下吞吐量都更高：%s。两轮顺序相反，"
               "%s同一测试两轮吞吐量相差最多 %.1f%%（%s %d 线程），%d 项中 %d 项在 5%% 以内。"
               % (total_tests, "，".join("%d 线程高 %.0f%%" % (t, (ratio[t] - 1) * 100) for t in levels),
                  "每一轮单独看 WebFlux 版也都在每个线程数下更高；" if each else "",
                  spread[worst], NAME[worst[0]], worst[1], len(spread), sum(1 for v in spread.values() if v <= 5))))
    add(("p", "（2）两个版本的吞吐量都在 %d～%d 线程时达到最高（MVC 版 %s 次/秒，WebFlux 版 %s 次/秒），之后线程数再增加，吞吐量"
               "不升反略降，平均响应时间则大致随线程数成倍增长：符合“服务端处理能力已饱和，多出的请求只能排队”的规律"
               "（排队时间 ≈ 线程数 ÷ 吞吐量）。饱和的位置见 5.2。"
               % (min(best.values()), max(best.values()), n(tps("aop", best["aop"])), n(tps("flux", best["flux"])))))
    add(("p", "（3）差别最大的是尾部响应时间。400 线程时 MVC 版 P99 为 %s ms，WebFlux 版为 %s ms；%d 线程时分别为 %s ms 和 %s ms，"
               "最大值分别为 %s ms 和 %s ms。WebFlux 版的响应时间分布更集中：%d 线程时它的 P50 与 P99 只差 %s ms，MVC 版差 %s ms。"
               % (n(m(J, "aop", 400, "steady_p99_ms")), n(m(J, "flux", 400, "steady_p99_ms")), hi,
                  n(m(J, "aop", hi, "steady_p99_ms")), n(m(J, "flux", hi, "steady_p99_ms")),
                  n(m(J, "aop", hi, "steady_max_ms")), n(m(J, "flux", hi, "steady_max_ms")), hi,
                  n(m(J, "flux", hi, "steady_p99_ms") - m(J, "flux", hi, "steady_p50_ms")),
                  n(m(J, "aop", hi, "steady_p99_ms") - m(J, "aop", hi, "steady_p50_ms")))))

    add(("h2", "5.2 瓶颈在哪里"))
    rows_ = []
    for t in levels:
        for i in IMPLS:
            rows_.append([str(t), NAME[i], n(m(P, i, t, "CDWY1_cpu2s_avg"), 1), n(m(P, i, t, "CDWY5_cpu2s_avg"), 1),
                          n(m(P, i, t, "CDWY3_cpu2s_avg"), 1), n(m(P, i, t, "mysql_threads_running_avg"), 1),
                          n(m(P, i, t, "app_host_cpu_ms_per_req"), 2), n(m(P, i, t, "db_host_cpu_ms_per_req"), 2)])
    add(("table", "表6  各服务器 CPU 使用率（2 秒平均在统计区间内的均值，%）与每个请求的 CPU 时间（毫秒，2 核合计）",
         ["线程", "实现", "应用 CPU1", "MySQL CPU5", "压测 CPU3", "MySQL 运行线程", "应用 ms/请求", "MySQL ms/请求"], rows_,
         [1.1, 3.4, 1.7, 1.8, 1.7, 2.0, 1.9, 2.0]))
    add(("figure", os.path.join(CHARTS, "resources.png"), "图2  资源使用：两台服务器的 CPU、JVM 线程数和每个请求消耗的应用服务器 CPU 时间", 15.4))
    add(("p", "（1）压测机 CDWY3 的 CPU 使用率一直在 10%% 以下，压测机自检值的绝对值都小于 2 ms，压测机不是瓶颈。应用服务器 CDWY1 的 CPU "
               "使用率为 %s%%～%s%%，也没有用满。MySQL 服务器 CDWY5 最忙：MVC 版 100 线程以上时为 %s%%～%s%%，2 秒平均的峰值接近 100%%，"
               "其中大部分是系统态（内核收发网络包）。MySQL 只有 2 核，每个请求都要和它往返通信，所以 MySQL 服务器的 CPU 是两个版本"
               "共同的瓶颈，这也是吞吐量在 100 线程左右就到顶的原因。"
               % (n(min(m(P, i, t, "CDWY1_cpu2s_avg") for i in IMPLS for t in levels)),
                  n(max(m(P, i, t, "CDWY1_cpu2s_avg") for i in IMPLS for t in levels)),
                  n(min(m(P, "aop", t, "CDWY5_cpu2s_avg") for t in levels if t >= 100)),
                  n(max(m(P, "aop", t, "CDWY5_cpu2s_avg") for t in levels if t >= 100)))))
    add(("p", "（2）既然瓶颈在数据库，两个版本的差距就要看每个请求让数据库做多少事。按 MySQL 的命令计数器（mysqld-exporter 的 "
               "mysql_global_status_commands_total）统计，两个版本对 goods_product 都只执行 1 次主键查询，但附带的命令不同："))
    add(("table", "表7  每个请求发往 MySQL 的命令（100 线程，第 1 轮统计区间内的速率 ÷ 吞吐量）", ["实现", "业务查询", "附带命令", "合计往返"], [
        ["Spring MVC + JPA", "1 次 SELECT", "SET autocommit=0、COMMIT、SET autocommit=1：ProductService 类上有 @Transactional（实验三原代码）", "4 次"],
        ["WebFlux + R2DBC", "1 次 SELECT", "借出连接时的检查：SELECT 1（validation-query）和 1 次 PING", "3 次"],
    ], [3.2, 2.2, 8.2, 1.8]))
    add(("p", "MVC 版每个请求在 MySQL 上消耗 %s～%s ms CPU，WebFlux 版为 %s～%s ms。命令少一次、而且 WebFlux 版没有事务提交，"
               "数据库每秒能处理的请求就多，这是 WebFlux 版吞吐量更高的主要原因之一。两个版本都按指导书要求保持了相同的业务查询次数，"
               "但附带命令由各自框架的默认做法决定；如果给 MVC 版去掉只读查询上的事务，或让 WebFlux 版借出连接时不做检查，差距会变化。"
               "因此本实验的吞吐量差距不能全部归于“响应式”本身。"
               % (n(min(m(P, "aop", t, "db_host_cpu_ms_per_req") for t in levels), 2),
                  n(max(m(P, "aop", t, "db_host_cpu_ms_per_req") for t in levels), 2),
                  n(min(m(P, "flux", t, "db_host_cpu_ms_per_req") for t in levels), 2),
                  n(max(m(P, "flux", t, "db_host_cpu_ms_per_req") for t in levels), 2))))
    add(("p", "（3）应用服务器上则相反：WebFlux 版每个请求消耗的应用服务器 CPU 比 MVC 版多 %.0f%%～%.0f%%（%s～%s ms 对 %s～%s ms），"
               "线程数越多差距越大。Reactor 的操作符链、Netty 的编解码和更多的临时对象都要花 CPU，而这台服务器还有余量，所以没有影响吞吐量。"
               % (min(cpu_ratio.values()), max(cpu_ratio.values()),
                  n(min(m(P, "flux", t, "app_host_cpu_ms_per_req") for t in levels), 2),
                  n(max(m(P, "flux", t, "app_host_cpu_ms_per_req") for t in levels), 2),
                  n(min(m(P, "aop", t, "app_host_cpu_ms_per_req") for t in levels), 2),
                  n(max(m(P, "aop", t, "app_host_cpu_ms_per_req") for t in levels), 2))))
    for t in (200, hi):
        add(("figure", os.path.join(CHARTS, "cpu-t%d.png" % t),
             "图%d  %d 线程时各服务器的 CPU 使用率随时间变化（第 1 轮，2 秒平均）" % (3 if t == 200 else 4, t), 15.2))

    add(("h2", "5.3 线程模型与排队位置"))
    rows_ = []
    for t in levels:
        rows_.append([str(t), n(m(P, "aop", t, "app_live_threads_avg")), n(m(P, "flux", t, "app_live_threads_avg")),
                      n(m(J, "aop", t, "steady_avg_ms")), n(m(P, "aop", t, "server_avg_ms")),
                      n(m(J, "flux", t, "steady_avg_ms")), n(m(P, "flux", t, "server_avg_ms")),
                      n(m(P, "flux", t, "pool_pending_max")), n(m(P, "aop", t, "app_gc_pause_pct"), 1), n(m(P, "flux", t, "app_gc_pause_pct"), 1)])
    add(("table", "表8  JVM 线程、客户端与服务端测得的平均响应时间（毫秒）、连接池等待数与 GC 停顿占比（%）",
         ["线程", "MVC 线程", "Flux 线程", "MVC 客户端", "MVC 服务端", "Flux 客户端", "Flux 服务端", "Flux 等连接最多", "MVC GC", "Flux GC"],
         rows_, [1.1, 1.5, 1.5, 1.7, 1.7, 1.7, 1.7, 2.0, 1.3, 1.3]))
    add(("p", "“服务端”是 Spring 的 http_server_requests 指标，从框架开始处理请求算起；“客户端”是 JMeter 测得的时间，包含请求在"
               "服务器上开始处理之前的等待。"))
    add(("p", "（1）MVC 版每个请求占用一个 Tomcat 工作线程直到返回，JVM 线程数随压力增长到 %s 个（工作线程上限 300 加上 JVM 自身线程）。"
               "工作线程用完后，新连接只能在 Tomcat 的连接队列里等待：%d 线程时服务端测得的平均时间只有 %s ms，而客户端测得 %s ms，约 %s ms "
               "花在等待工作线程上。各连接等到工作线程的时间并不均匀（%d 线程时 P50 为 %s ms，最大为 %s ms），所以 MVC 版的 P99 和最大响应时间明显更长。"
               % (n(max(m(P, "aop", t, "app_live_threads_avg") for t in levels)), hi, n(m(P, "aop", hi, "server_avg_ms")),
                  n(m(J, "aop", hi, "steady_avg_ms")), n(m(J, "aop", hi, "steady_avg_ms") - m(P, "aop", hi, "server_avg_ms")),
                  hi, n(m(J, "aop", hi, "steady_p50_ms")), n(m(J, "aop", hi, "steady_max_ms")))))
    add(("p", "（2）WebFlux 版始终只有约 %s 个 JVM 线程：2 个 Netty 事件循环线程负责全部连接，查询数据库时不占用线程。请求一到就进入框架，"
               "然后在 R2DBC 连接池里排队等连接（%d 线程时最多 %s 个请求同时等待，即线程数减去 100 个连接）。所以它的服务端时间和客户端"
               "时间几乎相等；连接池按先来后到分配，响应时间分布更集中，尾部更短。"
               % (n(m(P, "flux", hi, "app_live_threads_avg")), hi, n(m(P, "flux", hi, "pool_pending_max")))))
    add(("p", "（3）代价是内存：上千个等待中的请求及其对象都留在堆里。800 线程以上时 WebFlux 版的 GC 停顿占时间的 %s%%～%s%%，"
               "MVC 版只有约 %s%%（两者堆上限都是 512 MB）。在本实验中这没有造成错误，但堆更小或请求更大时，响应式版本需要限制排队请求的数量"
               "（例如限制连接池等待数或在入口限流），否则会先遇到内存问题。"
               % (n(min(m(P, "flux", t, "app_gc_pause_pct") for t in levels if t >= 800), 1),
                  n(max(m(P, "flux", t, "app_gc_pause_pct") for t in levels if t >= 800), 1),
                  n(max(m(P, "aop", t, "app_gc_pause_pct") for t in levels if t >= 800), 1))))

    add(("h2", "5.4 JMeter HTML 报告"))
    add(("p", "下面是 JMeter 5.6.3 自带的报告生成器为第 1 轮 100、400、%d 线程生成的 HTML 报告截图（完整网页见 results/jmeter-html/）。"
               "每份只包含统计区间（第 60～240 秒）内开始的请求，样本数、平均和百分位响应时间与表 5 的第 1 轮数据一致。" % hi))
    k = 5
    for t in (100, 400, hi):
        for i in IMPLS:
            add(("figure", os.path.join(CHARTS, "jmeter-r1-%s-t%d.png" % (i, t)),
                 "图%d  JMeter 报告：%s %d 线程（results/jmeter-html/r1/%s-t%d）" % (k, NAME[i], t, i, t), 14.5))
            add(("figure", os.path.join(CHARTS, "jmeter-r1-%s-t%d-percentiles.png" % (i, t)),
                 "图%d  Response Time Percentiles：%s %d 线程" % (k + 1, NAME[i], t), 14.5))
            k += 2

    # 6
    add(("h1", "6 结论与适用边界"))
    add(("p", "（1）在本实验的条件下（一次主键查询的只读接口、2 核 MySQL 是瓶颈），WebFlux + R2DBC 版本的吞吐量在各线程数下高 %.0f%%～%.0f%%，"
               "高并发时 P99 和最大响应时间明显更短，JVM 线程数始终约 %s 个；两个版本都没有错误。"
               % ((min(ratio.values()) - 1) * 100, (max(ratio.values()) - 1) * 100, n(m(P, "flux", hi, "app_live_threads_avg")))))
    add(("p", "（2）吞吐量的优势有一部分来自每个请求发往数据库的命令更少（MVC 版有事务控制命令），而不是全部来自非阻塞模型。"
               "响应式版本真正稳定的优势是线程少、排队有序、尾部响应时间短；它的代价是每个请求消耗更多应用 CPU、排队请求多时 GC 压力大。"))
    add(("p", "（3）适合 WebFlux 的场景：并发连接多、每个请求大部分时间在等待 I/O（数据库、远程服务）、整条调用链都有非阻塞实现（R2DBC、"
               "WebClient），并且关注尾部延迟和线程资源。仍适合 Spring MVC 的场景：并发不高、业务逻辑以计算或复杂事务为主、依赖 JPA 的"
               "关联映射与延迟加载、团队更熟悉命令式代码和调试方式；在 JDK 21 上还可以用虚拟线程让 MVC 版承受更多并发连接而不改写代码。"))
    add(("p", "（4）局限：每台服务器只有 2 核、1.8 GB 内存，数据库很早就成为瓶颈，应用服务器的 CPU 差异没有反映到吞吐量上；只测了一个"
               "主键查询接口，没有测写入、关联查询和远程调用；两个版本附带的数据库命令不同，见 5.2。"))

    add(("h1", "参考资料"))
    for ref in ("[1] 实验五：WebFlux + R2DBC 商品查询性能对比测试，课程实验指导书。",
                "[2] Spring Framework Reference：Web on Reactive Stack（Spring WebFlux）；Web on Servlet Stack（Spring MVC）。",
                "[3] Spring Data Relational Reference：R2DBC；Spring Data JPA Reference Documentation。",
                "[4] Project Reactor Reference Guide：Mono、Flux 与背压。",
                "[5] r2dbc-pool 与 r2dbc-mysql（io.asyncer）项目文档：连接池参数与连接检查。",
                "[6] Apache JMeter User's Manual：Thread Group、CSV Data Set Config、Generating Report Dashboard。",
                "[7] Prometheus Documentation：recording rules、promtool tsdb dump、node_exporter、mysqld_exporter。"):
        add(("note", ref))

    add(("h1", "附录  提交材料与数据对应"))
    add(("note", "提交仓库：https://gitee.com/W2097382371/lab5-webflux-benchmark；完整材料（含学习文档）：https://github.com/Re1lya/lab5-webflux-benchmark"))
    add(("table", "附表  仓库内容", ["内容", "位置"], [
        ["基线程序（Spring MVC + JPA）", "productdemoaop/、core/（实验三代码，未修改）"],
        ["响应式程序（WebFlux + R2DBC）", "productdemoflux/"],
        ["数据", "data/teacher-product.sql.gz（实验三的商品数据）"],
        ["JMeter 测试计划与请求数据", "jmeter/ReadProduct.jmx、products.csv、run-test.sh"],
        ["部署", "deploy/docker/lab5-stack.yml、deploy/mysql/、deploy/scripts/（构建、部署、切换实现、整套压测）"],
        ["Prometheus 配置", "deploy/prometheus/lab5-scrape.yml、rules/recording.yml（2 秒平均 CPU 规则）"],
        ["%d 次测试原始 JTL" % total_tests, "results/r1、results/r2 各测试目录的 samples.jtl.gz"],
        ["JMeter HTML 报告", "results/jmeter-html/（第 1 轮 100、400、%d 线程，共 6 份，用浏览器打开 index.html）" % hi],
        ["监控数据", "results/prometheus-lab5.txt.gz；各测试的 monitor.json"],
        ["统计与图表", "results/统计与图表/ 下 jtl-summary-*、prom-summary-* 和 charts/"],
        ["接口一致性检查", "results/00-接口一致性/"],
    ], [4.4, 11.1]))
    return B, J, P, levels


def main():
    B, *_ = build()
    os.makedirs(OUT, exist_ok=True)
    docx_path = os.path.join(OUT, FILE_BASE + ".docx")
    render_docx(B, os.path.join(OUT, "templates", "paper-template.docx"), docx_path, HEADER,
                {"author": AUTHORS.replace("  ", " "), "title": TITLE, "subject": "实验五：WebFlux + R2DBC 与 Spring MVC + JPA 查询性能测试"})
    tmp = tempfile.mkdtemp(prefix="lab5-report-")
    try:
        html_path = os.path.join(tmp, "report.html")
        render_html(B, html_path, HEADER, TITLE)
        html_to_pdf(html_path, os.path.join(OUT, FILE_BASE + ".pdf"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("wrote", docx_path, "and PDF")


if __name__ == "__main__":
    main()
