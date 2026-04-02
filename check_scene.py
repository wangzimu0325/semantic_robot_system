import sys
sys.path.insert(0, '/mnt/c/Users/Administrator/Desktop/ue4/semantic_comm_system/semantic_comm_system')
try:
    import modules.scene_manager as sm
    print('OK')
    print('scenes:', [s['name'] for s in sm.ALL_SCENE_CONFIGS])
except Exception as e:
    print('ERROR:', e)
    import traceback; traceback.print_exc()
