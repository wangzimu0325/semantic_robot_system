#!/bin/bash
export ZHIPU_API_KEY='5ad46a8a316a4ae98a3d9d91b938d3d8.0kSDFqy6LhPcoShI'
cd /mnt/c/Users/Administrator/Desktop/ue4/semantic_comm_system/semantic_comm_system
python3 app.py > /tmp/flask_run.log 2>&1 &
FLASK_PID=$!
echo "Flask PID=$FLASK_PID"
sleep 15
echo "=== ALIVE CHECK ==="
kill -0 $FLASK_PID 2>/dev/null && echo "RUNNING" || echo "DIED"
echo "=== LOG ==="
cat /tmp/flask_run.log

