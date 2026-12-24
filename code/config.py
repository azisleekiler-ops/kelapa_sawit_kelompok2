"""Konfigurasi terpusat AI Sawit Lokal."""
from pathlib import Path
 
BASE = Path(__file__).resolve().parent.parent      # folder ai-sawit-lokal/
KB_DIR = BASE / "knowledge"                        # dokumen pengetahuan (.md / .txt)
DATA_DIR = BASE / "data"                           # data produksi (.csv)
INDEX_FILE = BASE / "index" / "kb_index.json"      # hasil indexing (vektor)
REPORT_DIR = BASE / "reports"                      # laporan otomatis (.docx)
 
OLLAMA_URL = "http://localhost:11434"
LLM_MODEL = "qwen2.5:3b"            # model bahasa lokal (cukup baik berbahasa Indonesia)
EMBED_MODEL = "bge-m3"              # model embedding lokal (sebelumnya nomic-embed-text)
 
CHUNK_SIZE = 600      # karakter per potongan teks
CHUNK_OVERLAP = 100   # tumpang tindih antar potongan
TOP_K = 3             # jumlah potongan konteks yang diambil
MIN_SCORE = 0.30      # skor kemiripan minimum agar konteks dianggap relevan
