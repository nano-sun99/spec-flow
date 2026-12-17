#!/usr/bin/env bash
# spec-flow 文档检查入口（单轨现行体系）：薄壳转发至 scripts/check_docs.py。
# 每项一行结果，末行「绿 / 红」；退出码 0 = 绿，1 = 红。

set -euo pipefail

CDPATH= cd -- "$(dirname -- "$0")/.." || { echo "[红] 进不了仓根目录"; echo "红"; exit 1; }

if ! command -v python3 >/dev/null 2>&1; then
  echo "[红] 找不到 python3，检查跑不起来"
  echo "红"
  exit 1
fi

exec env PYTHONIOENCODING=utf-8 python3 scripts/check_docs.py --root . "$@"
