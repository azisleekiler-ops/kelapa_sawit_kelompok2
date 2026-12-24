"""RAG: ambil konteks dari basis pengetahuan lalu minta LLM lokal menjawab."""
import ollama_client
from retriever import search
 
SYSTEM_PROMPT = (
    "Kamu adalah Asisten Sawit, pakar budidaya dan pengelolaan kelapa sawit. "
    "Jawab dalam bahasa Indonesia yang jelas dan ringkas. "
    "Gunakan HANYA informasi pada KONTEKS. Jika jawabannya tidak ada di KONTEKS, "
    "katakan bahwa informasi belum tersedia di basis pengetahuan dan sarankan "
    "berkonsultasi dengan agronom kebun. Jangan mengarang angka dosis."
)
 
 
def build_messages(question: str, contexts: list[dict], history=None):
    ctx = "\n\n".join(f"[{i+1}] ({c['source']}) {c['text']}" for i, c in enumerate(contexts))
    user = f"KONTEKS:\n{ctx or '(kosong)'}\n\nPERTANYAAN: {question}"
    msgs = [{"role": "system", "content": SYSTEM_PROMPT}]
    msgs += (history or [])[-4:]          # ingatan percakapan singkat
    msgs.append({"role": "user", "content": user})
    return msgs
 
 
def ask(question: str, history=None, stream=False):
    """Return (jawaban atau generator, daftar sumber)."""
    contexts = search(question)
    answer = ollama_client.chat(build_messages(question, contexts, history), stream=stream)
    return answer, contexts
