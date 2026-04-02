#!/bin/bash
set -e

echo '=== Step 1: apt install ==='
sudo apt-get update -qq 2>/dev/null
sudo apt-get install -y -qq python3-pip python3-dev xvfb libgl1-mesa-glx libglib2.0-0 2>/dev/null
echo 'apt done'

echo '=== Step 2: pip install ai2thor ==='
pip3 install ai2thor==5.0.0 -i https://pypi.tuna.tsinghua.edu.cn/simple
echo 'pip done'

echo '=== Step 3: verify import ==='
python3 -c "import ai2thor; print('AI2-THOR', ai2thor.__version__)"
echo 'import ok'
