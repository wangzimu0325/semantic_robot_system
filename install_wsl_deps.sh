#!/usr/bin/env bash
set -e

PROJECT_ROOT="${1:-$(cd "$(dirname "$0")" && pwd)}"

echo "[1/4] 安装系统依赖"
sudo apt-get update
sudo apt-get install -y python3 python3-pip python3-venv python3-dev xvfb libgl1-mesa-glx libglib2.0-0 curl

echo "[2/4] 创建 Linux 虚拟环境"
if [ ! -d "$PROJECT_ROOT/.venv-linux" ]; then
  python3 -m venv "$PROJECT_ROOT/.venv-linux"
fi

# shellcheck disable=SC1091
source "$PROJECT_ROOT/.venv-linux/bin/activate"

echo "[3/4] 安装 Python 依赖"
python -m pip install --upgrade pip
python -m pip install -r "$PROJECT_ROOT/semantic_comm_system/requirements.txt"

echo "[4/4] 校验关键模块"
python - <<'PY'
import flask, requests, PIL, numpy, torch
print('Python dependencies OK')
PY

echo "安装完成"
