#!/bin/bash
# 彻底杀掉所有 python 进程再重启
echo '[1] 杀掉所有 python 进程...'
kill -9 $(ps aux | grep '[p]ython' | awk '{print $2}') 2>/dev/null || true
sleep 3

echo '[2] 检查端口...'
ss -tlnp | grep 5000 && echo '端口仍占用!' || echo '端口已释放'

echo '[3] 启动 Flask...'
export ZHIPU_API_KEY='5ad46a8a316a4ae98a3d9d91b938d3d8.0kSDFqy6LhPcoShI'
export DISPLAY=:99
cd /mnt/c/Users/Administrator/Desktop/ue4/semantic_comm_system/semantic_comm_system
nohup python3 app.py > /tmp/flask_thor.log 2>&1 &
echo "[4] Flask PID: $!"
sleep 10
echo '[5] 验证服务...'
curl -s http://127.0.0.1:5000/ | grep -o 'main.js?v=[0-9]*' || (echo '服务未响应，日志:'; tail -10 /tmp/flask_thor.log)
