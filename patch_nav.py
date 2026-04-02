from pathlib import Path

p = Path(r"/mnt/c/Users/Administrator/Desktop/ue4/semantic_comm_system/semantic_comm_system/modules/ai2thor_adapter.py")
t = p.read_text(encoding="utf-8")

old_block = """NAV_ACTIONS = {
    'move_ahead': 'MoveAhead', 'move_back': 'MoveBack',
    'rotate_left': 'RotateLeft', 'rotate_right': 'RotateRight',
    'look_up': 'LookUp', 'look_down': 'LookDown',
}
"""
new_block = """NAV_ACTIONS = {
    'move_ahead': 'MoveAhead', 'move_back': 'MoveBack',
    'rotate_left': 'RotateLeft', 'rotate_right': 'RotateRight',
    'look_up': 'LookUp', 'look_down': 'LookDown',
}
# 更细腻的导航参数，避免默认90°大转向
NAV_ACTION_PARAMS = {
    'move_ahead': {'moveMagnitude': 0.15},
    'move_back': {'moveMagnitude': 0.15},
    'rotate_left': {'degrees': 15},
    'rotate_right': {'degrees': 15},
    'look_up': {'degrees': 10},
    'look_down': {'degrees': 10},
}
"""

if old_block in t:
    t = t.replace(old_block, new_block)

old_line = "event = self.controller.step(action=thor_action)"
new_line = "params = NAV_ACTION_PARAMS.get(action_key, {})\n            event = self.controller.step(action=thor_action, **params)"
if old_line in t:
    t = t.replace(old_line, new_line)

p.write_text(t, encoding="utf-8")
print("patched")
