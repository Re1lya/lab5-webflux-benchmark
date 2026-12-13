# 实验五 WebFlux + R2DBC 与 Spring MVC + JPA 商品查询性能对比

以实验三的商品查询程序（Spring MVC + Spring Data JPA，`productdemoaop`）为基线，新增 Spring WebFlux + Spring Data R2DBC 版本（`productdemoflux`）。两个版本连接同一个 MySQL 8.0、使用同一份商品数据，接口、校验逻辑和返回 JSON 完全相同；在 5 台 2 核服务器（Docker Swarm）上依次运行，用 JMeter 在 50～1600 线程下各测 240 秒、共两轮，并用 Prometheus 监控应用、JVM、主机和 MySQL。

> 结论见[实验报告](report/)；本页只做导航。Gitee 提交仓库：[W2097382371/lab5-webflux-benchmark](https://gitee.com/W2097382371/lab5-webflux-benchmark)（只含指导书要求的提交材料）。

## 目录

| 内容 | 位置 |
| --- | --- |
| 实验报告（PDF / 可编辑 Word） | [report/](report/) |
| 指导书要求逐条核查 | [report/实验五要求核查.md](report/实验五要求核查.md) |
| 操作手册（构建、部署、压测、监控、统计） | [docs/01-实验操作手册.md](docs/01-实验操作手册.md) |
| 知识笔记（Mono/Flux、事件循环、R2DBC 与踩坑） | [docs/02-知识笔记.md](docs/02-知识笔记.md) |
| 实验过程记录（时间线、问题与解决、环境改动） | [docs/03-实验过程记录.md](docs/03-实验过程记录.md) |
| 检查指引（集群、服务部署、跑测试、看监控、看代码） | [docs/04-检查指引.md](docs/04-检查指引.md) |
| 基线程序：Spring MVC + JPA | [productdemoaop/](productdemoaop/)、[core/](core/)（实验三代码，未修改） |
| 响应式程序：Spring WebFlux + R2DBC | [productdemoflux/](productdemoflux/) |
| 商品数据 | [data/teacher-product.sql.gz](data/)（实验三的导出文件） |
| JMeter 测试计划与请求数据 | [jmeter/](jmeter/)：`ReadProduct.jmx`、`products.csv`、`run-test.sh` |
| 部署与测试脚本 | [deploy/](deploy/)：Swarm 部署文件、MySQL 配置、Prometheus 配置、构建/部署/切换/压测/导出脚本 |
| 统计与出图工具 | [tools/](tools/) |
| 原始 JTL、监控数据与统计图表 | [results/](results/) |
| JMeter HTML 报告（下载后用浏览器打开 `index.html`） | [results/jmeter-html/](results/jmeter-html/) |

## 接口

| 方法 | 路径 | 说明 | 成功响应 |
| --- | --- | --- | --- |
| GET | `/shops/{shopId}/products/{id}` | 管理员查询商品；需 `Authorization` 头；商品不属于该商铺返回 403，不存在返回 404，`shopId=0` 可查看全部 | HTTP 200，`errno=0`，`data` 为商品信息 |

两个版本都监听 8080 端口，测试时只运行其中一个（`deploy/scripts/switch-impl.sh aop|flux`），JMeter 计划不用修改。

## 快速复现

```bash
cd clonefactory && mvn -B install && cd ..        # 实验三的注解处理器
mvn -B package                                     # 编译两个版本（含 WebFlux 版单元测试）
```

部署、压测和统计步骤见[操作手册](docs/01-实验操作手册.md)。

## 说明

- 仓库不含任何账号密码：数据库密码在服务器上随机生成，保存在 Docker secret 中。
- 基线代码来自课程仓库 [mingqcn/spring-fundamentals](https://gitee.com/mingqcn/spring-fundamentals)（实验三“4. SpringAOP”），按指导书要求保持不变。
- 报告成员：温家正、姚景云、杜奕含、陈浩贤。
