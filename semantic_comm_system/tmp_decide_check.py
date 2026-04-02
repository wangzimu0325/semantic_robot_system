import json, urllib.request
base='http://127.0.0.1:5000'

def post(path,payload):
    req=urllib.request.Request(base+path,data=json.dumps(payload).encode(),headers={'Content-Type':'application/json'},method='POST')
    with urllib.request.urlopen(req,timeout=60) as r:
        return json.loads(r.read().decode())

print('init...')
print(post('/api/scene/init', {'num_objects':5}).get('success'))
print('decide...')
r=post('/api/llm/decide', {'preset':'kitchen_tidy','llm_model':'openai/gpt-oss-120b:free'})
print('success', r.get('success'))
res=r.get('result',{})
print('reasoning', str(res.get('reasoning',''))[:220])
print('commands_n', len(res.get('commands',[])))
