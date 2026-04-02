import json
import requests

URL = 'https://open.bigmodel.cn/api/paas/v4/chat/completions'
KEY = '5ad46a8a316a4ae98a3d9d91b938d3d8.0kSDFqy6LhPcoShI'

payload = {
    'model': 'glm-4-plus',
    'messages': [
        {'role': 'system', 'content': '你是一个JSON生成器，只输出JSON。'},
        {'role': 'user', 'content': '只输出一个合法JSON对象，包含字段 ok=true'}
    ],
    'temperature': 0,
    'max_tokens': 64,
}
headers = {
    'Authorization': f'Bearer {KEY}',
    'Content-Type': 'application/json',
}
resp = requests.post(URL, headers=headers, json=payload, timeout=60)
print('STATUS', resp.status_code)
print(resp.text[:2000])

