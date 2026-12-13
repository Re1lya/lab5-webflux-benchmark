#!/bin/bash
# 在 Prometheus 服务器（服务器 D，CDWY4）上执行：导出一段时间内实验五相关的监控数据。
# 用法：bash prom-export.sh <起始UTC，如 2026-12-13T05:15:00Z> <结束UTC> <输出文件.txt.gz>
#
# Prometheus 开启了 basic auth。这里不经过 HTTP API，而是把与时间段重叠的 TSDB 数据块、WAL 和 head 块复制到快照目录
# （不改动正在运行的 Prometheus），用同一镜像里的 promtool 离线读取（promtool tsdb dump），最后删除快照。
# 输出每行一个样本：{标签...} 值 时间戳(毫秒)。包含记录规则 node:cpu_usage_percent（老师要求的 2 秒平均 CPU 使用率）。
set -euo pipefail
FROM=$1; TO=$2; OUT=$3
SRC=/var/lib/docker/volumes/lab_lab3-prometheus-data/_data
SNAP=/root/lab5/promsnap
IMG=lab3/prometheus:20261017
from_ms=$(( $(date -d "$FROM" +%s) * 1000 ))
to_ms=$(( $(date -d "$TO" +%s) * 1000 ))

rm -rf "$SNAP"; mkdir -p "$SNAP"
for b in "$SRC"/01*/; do
  [ -f "$b/meta.json" ] || continue
  if python3 -c 'import json,sys; m=json.load(open(sys.argv[1])); sys.exit(0 if m["maxTime"] >= int(sys.argv[2]) and m["minTime"] <= int(sys.argv[3]) else 1)' \
      "$b/meta.json" "$from_ms" "$to_ms"; then
    cp -a "$b" "$SNAP/"
  fi
done
cp -a "$SRC/wal" "$SRC/chunks_head" "$SNAP/"
mkdir -p "$SNAP/.sandbox"

NODE='{__name__=~"node_cpu_seconds_total|node_memory_MemAvailable_bytes|node_load1|node_network_receive_bytes_total|node_network_transmit_bytes_total",job="node"}'
APP='{__name__=~"up|process_cpu_usage|jvm_threads_live_threads|jvm_memory_used_bytes|jvm_gc_pause_seconds_sum|jvm_gc_pause_seconds_count|http_server_requests_seconds_count|http_server_requests_seconds_sum|http_server_requests_active_seconds_count|executor_active_threads|r2dbc_pool_.*",job="lab5-app"}'
MYSQL='{__name__=~"mysql_up|mysql_global_status_threads_running|mysql_global_status_threads_connected|mysql_global_status_questions|mysql_global_status_commands_total|mysql_global_status_innodb_row_ops_total|mysql_global_status_bytes_received|mysql_global_status_bytes_sent",job="lab5-mysql"}'

docker run --rm --user 0:0 --memory 768m -v "$SNAP":/data --entrypoint /bin/promtool "$IMG" \
  tsdb dump --sandbox-dir-root=/data/.sandbox --min-time="$from_ms" --max-time="$to_ms" \
  --match="$NODE" --match="$APP" --match="$MYSQL" --match='{__name__="node:cpu_usage_percent"}' /data | gzip > "$OUT"
rm -rf "$SNAP"
echo "exported $(zcat "$OUT" | wc -l) samples to $OUT"
