#!/bin/bash
# 实验五正式测试的编排（在能免密 SSH 到 CDWY1、CDWY3 的客户端上执行）。
#   LAB_SSH：SSH 辅助命令，用法 $LAB_SSH <cdwy1|cdwy3> '<命令>'
# 两轮：第 1 轮先 aop（Spring MVC + JPA）后 flux（WebFlux + R2DBC），第 2 轮顺序相反。
# 每种实现：switch-impl.sh 切换并重新启动 → 100 线程预热 120 秒（不参与统计）→ 50/100/200/400/800/1600 线程各 240 秒，
# 升压 = 线程数 ÷ 20 秒（20～60 秒），统计第 60～240 秒；测试之间间隔 30 秒。
# 结果在 CDWY3 的 /root/lab5/results/r<轮>/<实现>-t<线程数>/；已完成的测试（有 end.txt 且 JTL 非空）自动跳过，中断后重跑即续。
set -uo pipefail
: "${LAB_SSH:?set LAB_SSH}"
LEVELS=${LEVELS:-"50 100 200 400 800 1600"}
ROUNDS=${ROUNDS:-"1 2"}
DURATION=${DURATION:-240}; WARMUP=${WARMUP:-120}; GAP=${GAP:-30}
RES=/root/lab5/results
JENV='source /etc/profile.d/lab3-tools.sh; cd /root/lab5/jmeter'
ts() { date '+%m-%d %H:%M:%S'; }
s() { "$LAB_SSH" "$@" 2> >(grep -v -E 'post-quantum|store now|pq.html' >&2); }
done_test() { s cdwy3 "test -s $1/end.txt && test -s $1/samples.jtl"; }
ramp_of() { local r=$(( $1 / 20 )); [ $r -lt 20 ] && r=20; [ $r -gt 60 ] && r=60; echo $r; }
heap_of() { if [ "$1" -ge 800 ]; then echo "-Xms512m -Xmx768m -XX:MaxMetaspaceSize=128m"; else echo "-Xms256m -Xmx512m -XX:MaxMetaspaceSize=128m"; fi; }

run_impl() {
  local r=$1 impl=$2 t d ramp pending=0
  for t in $LEVELS; do done_test $RES/r$r/$impl-t$t || pending=1; done
  if [ $pending = 0 ]; then echo "$(ts) r$r $impl 已完成，跳过"; return 0; fi
  echo "$(ts) == 第 $r 轮 $impl：切换并重新启动"
  s cdwy1 "bash /root/lab5/repo/deploy/scripts/switch-impl.sh $impl" || return 1
  echo "$(ts)   预热 100 线程 ${WARMUP}s"
  s cdwy3 "$JENV; mkdir -p $RES/r$r; bash run-test.sh 172.31.1.202 8080 100 10 $WARMUP $RES/r$r/_warmup-$impl >/dev/null; \
    grep 'summary =' $RES/r$r/_warmup-$impl/console.log | tail -1 | sed 's/^/$impl-warmup /' >> $RES/r$r/warmups.log; rm -f $RES/r$r/_warmup-$impl/samples.jtl" || return 1
  sleep $GAP
  for t in $LEVELS; do
    d=$RES/r$r/$impl-t$t
    if done_test $d; then echo "$(ts)   $impl t=$t 已完成"; continue; fi
    ramp=$(ramp_of $t)
    echo "$(ts) ▶ 第 $r 轮 $impl t=$t（升压 ${ramp}s，持续 ${DURATION}s）"
    s cdwy3 "$JENV; JMETER_HEAP='$(heap_of $t)' bash run-test.sh 172.31.1.202 8080 $t $ramp $DURATION $d" | sed 's/^/    /'
    done_test $d || { echo "$(ts) !! $impl t=$t 没有结果"; return 1; }
    sleep $GAP
  done
}

echo "$(ts) 开始：轮次 $ROUNDS，线程 $LEVELS"
for r in $ROUNDS; do
  if [ "$r" = 1 ]; then order="aop flux"; else order="flux aop"; fi
  for impl in $order; do run_impl $r $impl || { echo "$(ts) SUITE-FAILED（第 $r 轮 $impl）"; exit 1; }; done
done
s cdwy1 "bash /root/lab5/repo/deploy/scripts/switch-impl.sh aop" >/dev/null
echo "$(ts) SUITE-DONE"
