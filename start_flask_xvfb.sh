#!/bin/bash
# 先启动 Xvfb，再启动 Flask（带 DISPLAY=:99 让 AI2-THOR 能正常初始化）

PROJ="/mnt/c/Users/Administrator/Desktop/ue4/semantic_comm_system/semantic_comm_system"
LOGFILE="/tmp/flask_run.log"
ZHIPU_API_KEY="5ad46a8a316a4ae98a3d9d91b938d3d8.0kSDFqy6LhPcoShI"

echo "[1] 停止旧进程..."
pkill -f 'python3 app.py' 2>/dev/null || true
pkill -f 'Xvfb :99' 2>/dev/null || true
sleep 2

echo "[2] 启动 Xvfb :99..."
Xvfb :99 -screen 0 1280x720x24 >/dev/null 2>&1 &
XVFB_PID=$!
echo "Xvfb PID=$XVFB_PID"
sleep 3

echo "[3] 检查 Xvfb..."
DISPLAY=:99 xdpyinfo >/dev/null 2>&1 && echo "Xvfb OK" || echo "Xvfb FAILED (may continue anyway)"

echo "[4] 启动 Flask..."
cd "$PROJ"
export DISPLAY=:99
export ZHIPU_API_KEY="$ZHIPU_API_KEY"
export LLM_PROVIDER="zhipu"
export ZHIPU_MODEL="glm-4-flash"
export ENABLE_AI2THOR="1"
export HOST="0.0.0.0"
export PORT="5000"

# 追加日志而不是覆盖，便于排查历史错误
echo "======= $(date) FLASK START =======" >> "$LOGFILE"
nohup python3 app.py >> "$LOGFILE" 2>&1 </dev/null &
FLASK_PID=$!
echo "Flask PID=$FLASK_PID"

echo "[5] 等待 Flask 启动 (15s)..."
sleep 15

echo "[6] 检查状态..."
ss -ltnp | grep 5000 && echo "PORT_OK" || echo "PORT_NOT_LISTENING"
curl -s --max-time 8 http://127.0.0.1:5000/api/llm/status && echo ""
echo ""
echo "=== 最近日志 ==="
tail -n 20 "$LOGFILE"

