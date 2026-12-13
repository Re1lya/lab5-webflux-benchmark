#!/bin/bash
# 切换被测实现：先把另一个应用缩到 0 并等它的容器退出，再把要测的应用缩到 0 → 1（总是新启动一个容器和 JVM），
# 等 /actuator/health 返回 UP。两个应用不会同时运行。
# 用法（在 CDWY1 执行）：bash switch-impl.sh <aop|flux|none>
set -euo pipefail
case "${1:?aop|flux|none}" in
  aop)  ON=lab5_productdemoaop;  OFF=lab5_productdemoflux ;;
  flux) ON=lab5_productdemoflux; OFF=lab5_productdemoaop ;;
  none) ON=""; OFF="lab5_productdemoaop lab5_productdemoflux" ;;
  *) echo "usage: $0 aop|flux|none" >&2; exit 2 ;;
esac
for s in $OFF ${ON}; do docker service scale -d "$s=0" >/dev/null; done
for i in $(seq 1 60); do
  n=$(docker ps -q --filter name=lab5_productdemo | wc -l)
  [ "$n" -eq 0 ] && break; sleep 2
done
[ -z "$ON" ] && { echo "both stopped"; exit 0; }
docker service scale -d "$ON=1" >/dev/null
for i in $(seq 1 90); do
  if curl -fsS -m 2 127.0.0.1:8080/actuator/health 2>/dev/null | grep -q UP; then
    echo "$ON up ($(docker ps --filter name=$ON --format '{{.ID}} {{.Status}}'))"; exit 0
  fi
  sleep 2
done
echo "$ON did not become healthy" >&2; docker service ps --no-trunc "$ON" | head -5 >&2; exit 1
