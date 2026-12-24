"""Pembungkus sederhana untuk REST API Ollama (berjalan 100% lokal)."""
import json
import requests
from config import OLLAMA_URL, LLM_MODEL, EMBED_MODEL
 
 
def embed(texts: list[str]) -> list[list[float]]:
    """Ubah daftar teks menjadi vektor embedding."""
    r = requests.post(f"{OLLAMA_URL}/api/embed",
                      json={"model": EMBED_MODEL, "input": texts}, timeout=120)
    r.raise_for_status()
    return r.json()["embeddings"]
 
 
def chat(messages: list[dict], stream: bool = False):
    """Kirim percakapan ke LLM lokal. stream=True -> generator potongan teks."""
    payload = {"model": LLM_MODEL, "messages": messages, "stream": stream,
               "options": {"temperature": 0.2}}
    if not stream:
        r = requests.post(f"{OLLAMA_URL}/api/chat", json=payload, timeout=300)
        r.raise_for_status()
        return r.json()["message"]["content"]
    return _stream(payload)
 
 
def _stream(payload):
    with requests.post(f"{OLLAMA_URL}/api/chat", json=payload,
                       stream=True, timeout=300) as r:
        r.raise_for_status()
        for line in r.iter_lines():
            if line:
                data = json.loads(line)
                if not data.get("done"):
                    yield data["message"]["content"]
 
 
def is_alive() -> bool:
    try:
        return requests.get(OLLAMA_URL, timeout=2).status_code == 200
    except requests.RequestException:
        return False
