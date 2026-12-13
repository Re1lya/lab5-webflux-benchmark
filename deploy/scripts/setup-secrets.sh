#!/bin/bash
# 在 Swarm 管理节点（CDWY1）上执行一次：随机生成 MySQL root、demouser、exporter 的密码，存为 Docker secret。
# 密码只存在 Docker secret 中，不写入仓库、不打印；已存在的 secret 不覆盖。
set -euo pipefail
have() { docker secret inspect "$1" >/dev/null 2>&1; }
if have lab5_mysql_root_password; then
  echo "lab5 secrets already exist, nothing to do"; exit 0
fi
ROOT_PW=$(openssl rand -hex 16)
DEMO_PW=$(openssl rand -hex 16)
EXPORTER_PW=$(openssl rand -hex 16)
printf '%s' "$ROOT_PW" | docker secret create lab5_mysql_root_password - >/dev/null
printf '%s' "$DEMO_PW" | docker secret create lab5_demouser_password - >/dev/null
printf '%s' "$EXPORTER_PW" | docker secret create lab5_exporter_password - >/dev/null
printf '[client]\nuser=exporter\npassword=%s\n' "$EXPORTER_PW" | docker secret create lab5_exporter_mycnf - >/dev/null
printf 'spring.datasource.password=%s\n' "$DEMO_PW" | docker secret create lab5_aop_properties_v1 - >/dev/null
printf 'spring.r2dbc.password=%s\n' "$DEMO_PW" | docker secret create lab5_flux_properties_v1 - >/dev/null
unset ROOT_PW DEMO_PW EXPORTER_PW
docker secret ls --format '{{.Name}}' | grep '^lab5_'
