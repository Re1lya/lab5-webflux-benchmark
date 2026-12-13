#!/bin/bash
# 由 MySQL 官方镜像在首次初始化时 source 执行（文件不能有可执行权限，否则不会 source，docker_process_sql 不可用）（01-oomall_demo.sql.gz 已装入实验三的商品数据之后）。
# demouser：两个应用共用的账号，只读；exporter：mysqld-exporter 采集 MySQL 运行指标用。
# 密码来自 Docker secret，不出现在仓库和日志里。
set -e
DEMO_PW=$(cat /run/secrets/lab5_demouser_password)
EXPORTER_PW=$(cat /run/secrets/lab5_exporter_password)
docker_process_sql --database=mysql <<SQL
CREATE USER 'demouser'@'%' IDENTIFIED BY '${DEMO_PW}';
GRANT SELECT ON oomall_demo.* TO 'demouser'@'%';
CREATE USER 'exporter'@'%' IDENTIFIED BY '${EXPORTER_PW}' WITH MAX_USER_CONNECTIONS 3;
GRANT PROCESS, REPLICATION CLIENT, SELECT ON *.* TO 'exporter'@'%';
FLUSH PRIVILEGES;
SQL
