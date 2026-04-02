import json, urllib.request
with urllib.request.urlopen('http://127.0.0.1:5000/api/llm/status', timeout=20) as r:
    d=json.loads(r.read().decode())
print(d)
print('has_last_error', 'last_error' in d)
