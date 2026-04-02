#!/bin/bash
export ZHIPU_API_KEY='5ad46a8a316a4ae98a3d9d91b938d3d8.0kSDFqy6LhPcoShI'
cd /mnt/c/Users/Administrator/Desktop/ue4/semantic_comm_system/semantic_comm_system
nohup python3 app.py > /tmp/flask_thor.log 2>&1 &
echo "Flask PID=$!"

