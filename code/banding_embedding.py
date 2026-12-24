"""Membandingkan model pencari dokumen (embedding) dengan soal yang sama.
Hanya menguji pencarian: indeks dan pengaturan aplikasi tidak diubah.
Jalankan: python code/banding_embedding.py"""
from datetime import datetime
import numpy as np
import requests
from docx import Document
from docx.shared import Pt
from config import KB_DIR, OLLAMA_URL, REPORT_DIR, TOP_K
from evaluasi import UJI
from indexer import split_text
from uji_sendiri import baca_soal

# (nama di laporan, model, awalan untuk pertanyaan, awalan untuk dokumen)
CARA = [
    ("nomic-embed-text (sekarang)", "nomic-embed-text", "", ""),
    ("nomic-embed-text + awalan", "nomic-embed-text", "search_query: ", "search_document: "),
    ("bge-m3", "bge-m3", "", ""),
]


def embed(model, teks):
    r = requests.post(f"{OLLAMA_URL}/api/embed", json={"model": model, "input": teks}, timeout=600)
    if r.status_code == 404:
        raise SystemExit(f"Model {model} belum ada. Jalankan: ollama pull {model}")
    r.raise_for_status()
    v = np.array(r.json()["embeddings"], dtype=float)
    return v / (np.linalg.norm(v, axis=1, keepdims=True) + 1e-9)


def main():
    soal = [(t, d) for t, _, d in baca_soal() if d != "-"]
    for tanya, _, awalan in UJI:
        if awalan:
            soal.append((tanya, next(f.name for f in KB_DIR.iterdir() if f.name.startswith(awalan))))
    potongan = [(f.name, p) for f in sorted(KB_DIR.iterdir()) if f.suffix in (".md", ".txt")
                for p in split_text(f.read_text(encoding="utf-8"))]
    print(f"{len(soal)} soal, {len(potongan)} potongan dokumen")

    kolom, ringkas = [], []
    for nama, model, aw_tanya, aw_dok in CARA:
        print("Menguji", nama, "...")
        d = embed(model, [aw_dok + p for _, p in potongan])
        q = embed(model, [aw_tanya + t for t, _ in soal])
        peringkat = []
        for skor, (_, benar) in zip(q @ d.T, soal):
            urut = [potongan[i][0] for i in np.argsort(-skor)]
            peringkat.append(urut.index(benar) + 1)
        kolom.append(peringkat)
        ringkas.append((nama, sum(p == 1 for p in peringkat), sum(p <= TOP_K for p in peringkat)))

    n = len(soal)
    doc = Document()
    doc.add_heading("Perbandingan Model Pencari Dokumen", 0)
    doc.add_paragraph(f"Waktu uji: {datetime.now():%d-%m-%Y %H:%M}. Jumlah soal: {n}. "
                      f"Angka pada tabel kedua adalah peringkat dokumen yang tepat. "
                      f"Peringkat 1 sampai {TOP_K} berarti dokumen itu diberikan ke AI.")
    for judul, baris in (
        (["Cara", "Tepat di urutan 1", f"Masuk {TOP_K} besar"],
         [(a, f"{b} dari {n}", f"{c} dari {n}") for a, b, c in ringkas]),
        (["Pertanyaan", "Dokumen yang tepat", *[c[0] for c in CARA]],
         [(t, dok, *[k[i] for k in kolom]) for i, (t, dok) in enumerate(soal)])):
        t = doc.add_table(rows=0, cols=len(judul))
        t.style = "Table Grid"
        for isi in [judul, *baris]:
            for sel, v in zip(t.add_row().cells, isi):
                sel.text = str(v)
                for r in sel.paragraphs[0].runs:
                    r.font.size = Pt(9)
        doc.add_paragraph()
    REPORT_DIR.mkdir(exist_ok=True)
    out = REPORT_DIR / f"banding_embedding_{datetime.now():%Y%m%d_%H%M}.docx"
    doc.save(out)
    print("\n=== RINGKASAN ===")
    for a, b, c in ringkas:
        print(f"{a}: urutan 1 = {b} dari {n} | masuk {TOP_K} besar = {c} dari {n}")
    print("Tersimpan:", out)


if __name__ == "__main__":
    main()
