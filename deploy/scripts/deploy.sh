#!/bin/bash
# 在 Swarm 管理节点（CDWY1）上部署实验五的 stack（服务名前缀 lab5_）。
# 需要：setup-secrets.sh 已执行；/root/.config/lab5/deploy.env 中有 AOP_IMAGE、FLUX_IMAGE；
# CDWY5 上已准备 /root/lab5/mysql/{conf.d,initdb}（见操作手册）。
set -euo pipefail
cd "$(dirname "$0")/../docker"
set -a; source /root/.config/lab5/deploy.env; set +a
docker node update --label-add lab5_role=mysql "${MYSQL_NODE:?MYSQL_NODE}" >/dev/null
docker stack deploy --resolve-image never -c lab5-stack.yml lab5
docker stack services lab5
