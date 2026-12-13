#!/bin/bash
# 把压测机（CDWY3）上一轮测试的原始结果下载到本地 results/<轮次>/。
# 每次测试保留：samples.jtl.gz（原始 JTL，gzip -9 压缩，解压即得原文件）、params.txt、start.txt/end.txt（UTC）、console.log；
# 轮次目录下的 warmups.log 是每次切换后预热的 JMeter 汇总行。
# 用法：LAB_SSH=/path/to/lab-ssh.sh bash deploy/scripts/collect-results.sh <轮次，如 r1> [本地目录]
set -euo pipefail
: "${LAB_SSH:?请设置 LAB_SSH（SSH 辅助命令）}"
ROUND=${1:?轮次}
DEST=${2:-results/$ROUND}
mkdir -p "$DEST"
"$LAB_SSH" cdwy3 "cd /root/lab5/results/$ROUND && for d in */; do [ -f \"\$d/samples.jtl\" ] && gzip -9 -k -f \"\$d/samples.jtl\"; done; \
  tar -cf - \$(ls -d */samples.jtl.gz */params.txt */start.txt */end.txt */console.log warmups.log 2>/dev/null | grep -v '^_')" 2>/dev/null \
  | tar -xf - -C "$DEST"
echo "collected into $DEST: $(ls -d "$DEST"/*/ | wc -l | tr -d ' ') runs, $(du -sh "$DEST" | cut -f1)"
