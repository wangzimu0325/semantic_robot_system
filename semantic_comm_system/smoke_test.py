import json
import urllib.request

BASE = 'http://127.0.0.1:5000'

def post(path, payload, timeout=120):
    req = urllib.request.Request(
        BASE + path,
        data=json.dumps(payload).encode('utf-8'),
        headers={'Content-Type': 'application/json'},
        method='POST',
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode('utf-8'))

def get(path, timeout=30):
    with urllib.request.urlopen(BASE + path, timeout=timeout) as r:
        return json.loads(r.read().decode('utf-8'))

try:
    status = get('/api/llm/status')
    print('LLM_STATUS', json.dumps(status, ensure_ascii=False))

    scene = post('/api/scene/init', {'num_objects': 8}, timeout=120)
    print('SCENE_INIT', scene.get('success'), scene.get('simulator', {}).get('backend'), scene.get('simulator', {}).get('scene'))

    nav = post('/api/scene/navigate', {'action': 'rotate_right'}, timeout=30)
    print('NAV', nav.get('success'), nav.get('action'), nav.get('error'))

    sem = post('/api/semantic/encode', {'snr_db': 15, 'drop_rate': 0.1}, timeout=180)
    print('SEM', sem.get('success'), sem.get('compression_ratio'), sem.get('total_time_ms'))

    pipe = post('/api/llm/full_pipeline', {'preset': 'kitchen_tidy', 'snr_db': 15, 'drop_rate': 0.1}, timeout=240)
    print('PIPE', pipe.get('success'), len(pipe.get('animations', [])), len(pipe.get('ai2thor_trace', [])))
except Exception as e:
    print('TEST_ERROR', str(e))
