"""Automation 1: pantau folder knowledge/, otomatis re-index saat ada file baru/berubah.
Jalankan: python watcher.py   (biarkan terminal terbuka, atau jadikan service)"""
import time
from config import KB_DIR
import indexer
 
 
def snapshot() -> dict:
    return {f.name: f.stat().st_mtime for f in KB_DIR.glob("*") if f.suffix in (".md", ".txt")}
 
 
def main(interval: int = 10):
    print(f"[watcher] memantau {KB_DIR} setiap {interval} detik. Ctrl+C untuk berhenti.")
    last = {}
    while True:
        now = snapshot()
        if now != last:
            print("[watcher] perubahan terdeteksi -> indexing...")
            try:
                indexer.build_index()
                last = now
            except Exception as e:           # Ollama mati dll: coba lagi di putaran berikutnya
                print("[watcher] gagal, akan dicoba lagi:", e)
        time.sleep(interval)
 
 
if __name__ == "__main__":
    main()
