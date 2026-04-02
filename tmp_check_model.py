import requests

resp = requests.post(
    'http://127.0.0.1:5000/api/llm/check_model',
    json={'model_id': 'glm-4-plus'},
    timeout=30,
)
print(resp.status_code)
print(resp.text)

