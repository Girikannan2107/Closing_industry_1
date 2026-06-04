# test_ollama_directly.py
import requests
import time
import json

url = "http://localhost:11434/api/generate"
payload = {
    "model": "llama3.1",
    "prompt": "Say hello and output a simple valid JSON: {\"message\": \"hello\"}",
    "stream": False,
    "format": "json"
}

t0 = time.time()
print("Sending request to Ollama...")
try:
    response = requests.post(url, json=payload, timeout=60)
    response.raise_for_status()
    duration = time.time() - t0
    print(f"Success! Duration: {duration:.2f} seconds")
    print(json.dumps(response.json(), indent=2))
except Exception as e:
    print(f"Failed: {e}")
