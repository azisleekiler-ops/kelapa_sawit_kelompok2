"""Membaca dokumen pengetahuan -> memecah -> embedding -> simpan indeks JSON.
Bersifat inkremental: hanya file yang berubah (hash berbeda) yang di-embed ulang."""
import hashlib
import json
from config import KB_DIR, INDEX_FILE, CHUNK_SIZE, CHUNK_OVERLAP, EMBED_MODEL
import ollama_client
 
 
def split_text(text: str, size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP):
    """Pecah teks per paragraf lalu gabungkan hingga mendekati 'size' karakter."""
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks, current = [], ""
    for p in paragraphs:
        if len(current) + len(p) + 2 <= size:
            current = f"{current}\n\n{p}".strip()
        else:
            if current:
                chunks.append(current)
            tail = current[-overlap:] if current and overlap else ""
            current = f"{tail}\n\n{p}".strip() if tail else p
    if current:
        chunks.append(current)
    return chunks
 
 
def file_hash(path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest()
 
 
def load_index() -> dict:
    if INDEX_FILE.exists():
        return json.loads(INDEX_FILE.read_text(encoding="utf-8"))
    return {"files": {}, "chunks": []}
 
 
def build_index(embed_fn=None, verbose=True) -> dict:
    """Bangun/perbarui indeks. embed_fn dapat diganti saat pengujian."""
    embed_fn = embed_fn or ollama_client.embed
    index = load_index()
    if index.get("model") != EMBED_MODEL:              # model diganti -> semua vektor dibuat ulang
        if verbose and index["chunks"]:
            print(f"[index] model embedding berubah menjadi {EMBED_MODEL}, indeks dibuat ulang")
        index = {"model": EMBED_MODEL, "files": {}, "chunks": []}
    files = sorted(list(KB_DIR.glob("*.md")) + list(KB_DIR.glob("*.txt")))
    names = {f.name for f in files}
 
    # buang chunk milik file yang sudah dihapus
    index["chunks"] = [c for c in index["chunks"] if c["source"] in names]
    index["files"] = {k: v for k, v in index["files"].items() if k in names}
 
    changed = 0
    for f in files:
        h = file_hash(f)
        if index["files"].get(f.name) == h:
            continue                                   # tidak berubah -> lewati
        index["chunks"] = [c for c in index["chunks"] if c["source"] != f.name]
        parts = split_text(f.read_text(encoding="utf-8"))
        vectors = embed_fn(parts)
        for i, (t, v) in enumerate(zip(parts, vectors)):
            index["chunks"].append({"source": f.name, "id": i, "text": t, "vector": v})
        index["files"][f.name] = h
        changed += 1
        if verbose:
            print(f"[index] {f.name}: {len(parts)} potongan")
 
    INDEX_FILE.parent.mkdir(parents=True, exist_ok=True)
    INDEX_FILE.write_text(json.dumps(index, ensure_ascii=False), encoding="utf-8")
    if verbose:
        print(f"[index] selesai: {changed} file diperbarui, total {len(index['chunks'])} potongan")
    return index
 
 
if __name__ == "__main__":
    build_index()
