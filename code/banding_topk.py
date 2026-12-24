"""Latihan B.2: membandingkan TOP_K = 1, 3, dan 5, lalu menyimpan hasil ke Word.
config.py tidak diubah. Jalankan: python code/banding_topk.py"""
import time
from datetime import datetime
from docx import Document
from docx.enum.section import WD_ORIENT
from docx.shared import Pt
from config import REPORT_DIR, LLM_MODEL
import ollama_client
from evaluasi import UJI
from rag import build_messages
from retriever import search

NILAI = [1, 3, 5]


def uji(tanya, k):
    mulai = time.perf_counter()
    konteks = search(tanya, top_k=k)
    pertama, teks = None, ""
    for potongan in ollama_client.chat(build_messages(tanya, konteks), stream=True):
        if pertama is None and potongan.strip():
            pertama = time.perf_counter() - mulai
        teks += potongan
    total = time.perf_counter() - mulai
    return teks.strip(), [c["source"] for c in konteks], pertama or total, total


def tabel(doc, judul, baris):
    t = doc.add_table(rows=0, cols=len(judul))
    t.style = "Table Grid"
    for isi in [judul, *baris]:
        for sel, v in zip(t.add_row().cells, isi):
            sel.text = str(v)
            for r in sel.paragraphs[0].runs:
                r.font.size = Pt(9)


def main():
    if not ollama_client.is_alive():
        print("Ollama belum aktif. Buka Ollama dari Start Menu, lalu coba lagi.")
        return
    print("Menyiapkan model...")
    uji("Apa itu TBS?", 1)                       # pemanasan, tidak ikut dihitung
    hasil = {k: [] for k in NILAI}
    for no, (tanya, _, _) in enumerate(UJI):
        # urutan TOP_K digeser tiap soal supaya perbandingan waktu lebih adil
        g = no % len(NILAI)
        for k in NILAI[g:] + NILAI[:g]:
            print(f"[soal {no + 1}/{len(UJI)}] TOP_K={k}")
            hasil[k].append(uji(tanya, k))

    ringkas = []
    for k in NILAI:
        nilai = [(h, u[2]) for h, u in zip(hasil[k], UJI) if u[2]]
        tepat = sum(any(b.startswith(s) for b in h[1]) for h, s in nilai)
        n = len(hasil[k])
        ringkas.append([k, f"{tepat} dari {len(nilai)}", f"{sum(h[2] for h in hasil[k]) / n:.1f}",
                        f"{sum(h[3] for h in hasil[k]) / n:.1f}", f"... dari {n}"])

    doc = Document()
    s = doc.sections[0]
    s.orientation = WD_ORIENT.LANDSCAPE
    s.page_width, s.page_height = s.page_height, s.page_width
    doc.add_heading("Perbandingan TOP_K 1, 3, dan 5", 0)
    doc.add_paragraph(f"Waktu uji: {datetime.now():%d-%m-%Y %H:%M}. Model: {LLM_MODEL}. Jumlah soal: {len(UJI)}.")
    doc.add_heading("Ringkasan", 1)
    tabel(doc, ["TOP_K", "Sumber tepat ditemukan", "Kata pertama (detik)", "Jawaban selesai (detik)",
                "Jawaban benar (isi manual)"], ringkas)
    doc.add_heading("Jawaban per soal", 1)
    for i, (tanya, harapan, _) in enumerate(UJI):
        doc.add_paragraph(f"{i + 1}. {tanya}").runs[0].bold = True
        doc.add_paragraph(f"Diharapkan: {harapan}")
        tabel(doc, ["TOP_K", "Jawaban AI", "Sumber", "Selesai (detik)", "Benar?"],
              [[k, hasil[k][i][0], ", ".join(hasil[k][i][1]), f"{hasil[k][i][3]:.1f}", ""] for k in NILAI])
        doc.add_paragraph()
    REPORT_DIR.mkdir(exist_ok=True)
    out = REPORT_DIR / f"banding_topk_{datetime.now():%Y%m%d_%H%M}.docx"
    doc.save(out)
    print("\n=== RINGKASAN ===")
    for r in ringkas:
        print(f"TOP_K={r[0]}: sumber tepat {r[1]} | kata pertama {r[2]} detik | selesai {r[3]} detik")
    print("Tersimpan:", out)


if __name__ == "__main__":
    main()
