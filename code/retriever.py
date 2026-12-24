"""Pencarian semantik: cosine similarity antara pertanyaan dan potongan dokumen."""
import numpy as np
from config import TOP_K, MIN_SCORE, EMBED_MODEL
from indexer import load_index, build_index
import ollama_client
 
 
def search(query: str, top_k: int = TOP_K, embed_fn=None, index=None):
    embed_fn = embed_fn or ollama_client.embed
    if index is None:
        index = load_index()
        if index.get("model") != EMBED_MODEL:          # indeks lama tidak cocok dengan model baru
            index = build_index(verbose=False)
    if not index["chunks"]:
        return []
    q = np.array(embed_fn([query])[0], dtype=float)
    m = np.array([c["vector"] for c in index["chunks"]], dtype=float)
    scores = m @ q / (np.linalg.norm(m, axis=1) * np.linalg.norm(q) + 1e-9)
    order = np.argsort(-scores)[:top_k]
    return [{"score": float(scores[i]), **index["chunks"][i]}
            for i in order if scores[i] >= MIN_SCORE]
