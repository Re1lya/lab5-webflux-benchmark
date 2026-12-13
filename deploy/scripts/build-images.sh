#!/bin/bash
# 在服务器 B（CDWY1）上用两个模块的 jar 构建镜像（jar 由 mvn package 生成后复制到 /root/lab5/build/）。
# 用法：bash build-images.sh <标签>      例：bash build-images.sh lab5-1a2b3c4
set -euo pipefail
TAG=${1:?tag}
cd /root/lab5/build
for m in productdemoaop productdemoflux; do
  docker build -q --build-arg JAR_FILE=$m-0.0.1-SNAPSHOT.jar -f $m.Dockerfile -t xmu-javaee/$m:$TAG . >/dev/null
  echo "xmu-javaee/$m:$TAG $(docker image inspect xmu-javaee/$m:$TAG --format '{{.Id}}')"
done
