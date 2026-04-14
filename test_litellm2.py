import os, httpx, json
API_BASE = "http://localhost:4000"
headers = {
    "x-api-key": "sk-ant-fake-key",
    "anthropic-version": "2023-06-01",
    "content-type": "application/json",
}
payload = {
    "model": "qwen-max",
    "max_tokens": 8000,
    "temperature": 0.7,
    "system": "test",
    "messages": [{"role": "user", "content": "hello"}],
}
resp = httpx.post(f"{API_BASE}/v1/messages", headers=headers, json=payload, timeout=30)
print(resp.status_code)
print(resp.text)
