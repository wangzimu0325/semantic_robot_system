#!/usr/bin/env bash
set -e

PROJECT_ROOT="${1:-$(cd "$(dirname "$0")" && pwd)}"
APP_DIR="$PROJECT_ROOT/semantic_comm_system/semantic_comm_system"
VENV_DIR="$PROJECT_ROOT/.venv-linux"
PORT="${PORT:-5000}"

if [ -z "$ZHIPU_API_KEY" ]; then
  echo "[ERROR] 未检测到 ZHIPU_API_KEY 环境变量"
  exit 1
fi

if [ ! -d "$APP_DIR" ]; then
  echo "[ERROR] 应用目录不存在: $APP_DIR"
  exit 1
fi

export LLM_PROVIDER="${LLM_PROVIDER:-zhipu}"
export ZHIPU_MODEL="${ZHIPU_MODEL:-glm-4-flash}"
export LLM_MODEL="${LLM_MODEL:-$ZHIPU_MODEL}"
export DISPLAY="${DISPLAY:-:99}"
export ENABLE_AI2THOR="${ENABLE_AI2THOR:-1}"
export HF_ENDPOINT="${HF_ENDPOINT:-https://hf-mirror.com}"
export FLASK_APP=app.py

pkill -f 'python3 app.py' >/dev/null 2>&1 || true
pkill -f 'python app.py' >/dev/null 2>&1 || true
pkill Xvfb >/dev/null 2>&1 || true
sleep 1

if [ ! -d "$VENV_DIR" ]; then
  python3 -m venv "$VENV_DIR"
fi

# shellcheck disable=SC1091
source "$VENV_DIR/bin/activate"
python -m pip install --upgrade pip >/dev/null
python -m pip install -r "$PROJECT_ROOT/semantic_comm_system/requirements.txt" >/dev/null

Xvfb "$DISPLAY" -screen 0 1280x720x24 >/tmp/xvfb.log 2>&1 &
sleep 2

cd "$APP_DIR"
nohup python app.py >/tmp/flask_thor.log 2>&1 &
sleep 6
curl -s --max-time 15 "http://127.0.0.1:${PORT}/api/llm/status" || echo no_server
