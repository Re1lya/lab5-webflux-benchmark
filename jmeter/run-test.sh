#!/bin/bash
# 在压测机（服务器 A，CDWY3）上执行一次 JMeter 非 GUI 测试，结果放在独立目录：
#   samples.jtl（原始 JTL，CSV 格式；不保存 URL、线程名等统计用不到的字段）、jmeter.log、console.log、
#   start.txt/end.txt（UTC，用于对应 Prometheus 时间段）、params.txt（本次参数）
#
# 用法：bash run-test.sh <主机> <端口> <线程数> <升压秒数> <持续秒数> <输出目录>
# 例：  bash run-test.sh 172.31.1.202 8080 200 20 240 /root/lab5/results/r1/aop-t200
# 可选环境变量：JMETER_HEAP（默认 -Xms256m -Xmx512m），LOOPS（默认 -1，只按持续时间运行）
set -euo pipefail
cd "$(dirname "$0")"
HOST=$1; PORT=$2; THREADS=$3; RAMP=$4; DURATION=$5; OUT=$6
mkdir -p "$OUT"
# JMeter 的 -l/-j 是追加写入，同一目录重跑时先删掉上次的文件
rm -f "$OUT/samples.jtl" "$OUT/jmeter.log" "$OUT/console.log" "$OUT/start.txt" "$OUT/end.txt" "$OUT/params.txt"
export HEAP="${JMETER_HEAP:--Xms256m -Xmx512m -XX:MaxMetaspaceSize=128m}"
export JVM_ARGS="${JMETER_JVM_ARGS:--Xss256k}"
LOOPS=${LOOPS:--1}
printf 'plan=ReadProduct\nhost=%s\nport=%s\nthreads=%s\nrampTime=%s\nduration=%s\nloops=%s\nheap=%s\njvm_args=%s\n' \
  "$HOST" "$PORT" "$THREADS" "$RAMP" "$DURATION" "$LOOPS" "$HEAP" "$JVM_ARGS" > "$OUT/params.txt"
date -u +%Y-%m-%dT%H:%M:%S.%3NZ > "$OUT/start.txt"
jmeter -n -t ReadProduct.jmx \
  -Jhostname="$HOST" -Jport="$PORT" -Jthread="$THREADS" -JrampTime="$RAMP" -Jduration="$DURATION" -Jloops="$LOOPS" \
  -Jjmeter.save.saveservice.output_format=csv \
  -Jjmeter.save.saveservice.url=false -Jjmeter.save.saveservice.data_type=false \
  -Jjmeter.save.saveservice.idle_time=false -Jjmeter.save.saveservice.thread_name=false \
  -Jjmeter.save.saveservice.response_message=false -Jjmeter.save.saveservice.sent_bytes=false \
  -l "$OUT/samples.jtl" -j "$OUT/jmeter.log" > "$OUT/console.log" 2>&1
date -u +%Y-%m-%dT%H:%M:%S.%3NZ > "$OUT/end.txt"
grep 'summary =' "$OUT/console.log" | tail -1 || true
