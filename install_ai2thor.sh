#!/bin/bash
set -e

echo "=== Step 1: Update system ==="
sudo apt-get update -qq
sudo apt-get install -y -qq python3-pip python3-dev xvfb x11-utils libgl1-mesa-glx libglib2.0-0 > /dev/null 2>&1

echo "=== Step 2: Install AI2-THOR ==="
pip3 install -q ai2thor==5.0.0

echo "=== Step 3: Test AI2-THOR import ==="
python3 -c "import ai2thor; print('AI2-THOR version:', ai2thor.__version__)"

echo "=== Step 4: Start minimal AI2-THOR scene ==="
python3 << 'PYEOF'
import os
os.environ['DISPLAY'] = ':99'
from ai2thor.controller import Controller

print('Initializing AI2-THOR controller...')
controller = Controller(
    scene='FloorPlan1',
    width=400,
    height=300,
    agentMode='default',
    visibilityDistance=1.5,
    fieldOfView=90,
    headless=True
)

scene_name = controller.last_event.metadata.get('sceneName', 'Unknown')
agent_pos = controller.last_event.metadata.get('agent', {}).get('position', {})
obj_count = len(controller.last_event.metadata.get('objects', []))

print('Scene loaded:', scene_name)
print('Agent position:', agent_pos)
print('Visible objects:', obj_count)

event = controller.step(action='MoveAhead')
new_pos = event.metadata.get('agent', {}).get('position', {})
print('Action executed: MoveAhead')
print('New position:', new_pos)

controller.stop()
print('AI2-THOR test completed successfully!')
PYEOF

echo "=== All done! ==="
