import requests

key = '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'
url = 'https://openrouter.ai/api/v1/chat/completions'
headers = {
    'Authorization': f'Bearer {key}',
    'Content-Type': 'application/json',
}
models = [
    'google/gemma-3-4b-it:free',
    'qwen/qwen3-4b:free',
    'meta-llama/llama-3.2-3b-instruct:free',
    'openai/gpt-oss-20b:free',
    'mistralai/mistral-small-3.1-24b-instruct:free',
]
for m in models:
    payload = {
        'model': m,
        'messages': [
            {'role': 'system', 'content': '你是助手，只输出JSON'},
            {'role': 'user', 'content': '请输出 {"ok": true}'}
        ],
        'temperature': 0.1,
        'max_tokens': 40,
    }
    try:
        r = requests.post(url, headers=headers, json=payload, timeout=120)
        print(m, '=>', r.status_code)
        print(r.text[:220].replace('\n',' '))
        print('---')
        if r.status_code == 200:
            break
    except Exception as e:
        print(m, '=> EXC', e)
        print('---')
