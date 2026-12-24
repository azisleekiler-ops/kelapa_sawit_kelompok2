"""Latihan B.7: menguji AI dengan soal dari soal_uji.txt dan menghitung metrik Bab 8.2.
Jalankan: python code/uji_sendiri.py"""
import time
from datetime import datetime
from docx import Document
from docx.enum.section import WD_ORIENT
from docx.shared import Pt
from config import BASE, KB_DIR, REPORT_DIR, LLM_MODEL
import ollama_client
from rag import ask

SOAL = BASE / "soal_uji.txt"


def baca_soal():
    soal = []
    for no, baris in enumerate(SOAL.read_text(encoding="utf-8-sig").splitlines(), 1):
        if not baris.strip() or baris.strip().startswith("#"):
            continue
        bagian = [b.strip() for b in baris.split("|")]
        if len(bagian) != 3 or not all(bagian):
            raise SystemExit(f"Baris {no} di soal_uji.txt harus berisi 3 bagian yang dipisah tanda |")
        if bagian[2] != "-" and not (KB_DIR / bagian[2]).exists():
            raise SystemExit(f"Baris {no}: dokumen {bagian[2]} tidak ada di folder knowledge")
        soal.append(bagian)
    if not soal:
        raise SystemExit("soal_uji.txt masih kosong")
    return soal


def nilai(tulisan):
    while True:
        j = input(tulisan).strip().lower()
        if j in ("y", "t"):
            return j == "y"
        print("Ketik y atau t.")


def rasio(daftar):
    return f"{sum(daftar)} dari {len(daftar)} ({sum(daftar) / len(daftar):.0%})" if daftar else "tidak ada soal"


def main():
    soal = baca_soal()
    if not ollama_client.is_alive():
        raise SystemExit("Ollama belum aktif. Buka Ollama dari Start Menu, lalu coba lagi.")
    print("Menyiapkan model...")
    ask("Apa itu TBS?")                      # pemanasan, tidak ikut dihitung
    hasil = []
    for no, (tanya, harapan, dok) in enumerate(soal, 1):
        print(f"[{no}/{len(soal)}] {tanya}")
        mulai = time.perf_counter()
        aliran, konteks = ask(tanya, stream=True)
        pertama, teks = None, ""
        for p in aliran:
            if pertama is None and p.strip():
                pertama = time.perf_counter() - mulai
            teks += p
        hasil.append({"tanya": tanya, "harapan": harapan, "dok": dok, "jawab": teks.strip(),
                      "sumber": list(dict.fromkeys(k["source"] for k in konteks)), "detik": pertama or 0.0})

    print("\n=== PENILAIAN: bandingkan jawaban AI dengan jawaban yang benar ===")
    for no, h in enumerate(hasil, 1):
        print(f"\n{no}. {h['tanya']}\n   Jawaban AI   : {h['jawab']}\n   Yang benar   : {h['harapan']}")
        h["benar"] = nilai("   Jawaban AI benar? (y/t): ")

    dalam = [h for h in hasil if h["dok"] != "-"]
    luar = [h for h in hasil if h["dok"] == "-"]
    ringkas = [
        ("Akurasi jawaban", rasio([h["benar"] for h in hasil]), "80% atau lebih"),
        ("Ketepatan sumber", rasio([h["dok"] in h["sumber"] for h in dalam]), "90% atau lebih"),
        ("Penolakan tepat", rasio([h["benar"] for h in luar]), "100%"),
        ("Waktu sampai kata pertama", f"{sum(h['detik'] for h in hasil) / len(hasil):.1f} detik", "di bawah 10 detik"),
    ]

    doc = Document()
    s = doc.sections[0]
    s.orientation = WD_ORIENT.LANDSCAPE
    s.page_width, s.page_height = s.page_height, s.page_width
    doc.add_heading("Hasil Uji dengan Pertanyaan Sendiri", 0)
    doc.add_paragraph(f"Waktu uji: {datetime.now():%d-%m-%Y %H:%M}. Model: {LLM_MODEL}. "
                      f"Jumlah soal: {len(hasil)}, termasuk {len(luar)} di luar dokumen.")
    for judul, baris in (
        (["Metrik", "Hasil", "Target"], ringkas),
        (["No", "Pertanyaan", "Yang benar", "Jawaban AI", "Dokumen seharusnya", "Sumber ditemukan", "Detik", "Benar?"],
         [(i, h["tanya"], h["harapan"], h["jawab"], h["dok"], ", ".join(h["sumber"]), f"{h['detik']:.1f}",
           "Ya" if h["benar"] else "Tidak") for i, h in enumerate(hasil, 1)])):
        t = doc.add_table(rows=0, cols=len(judul))
        t.style = "Table Grid"
        for isi in [judul, *baris]:
            for sel, v in zip(t.add_row().cells, isi):
                sel.text = str(v)
                for r in sel.paragraphs[0].runs:
                    r.font.size = Pt(9)
        doc.add_paragraph()
    REPORT_DIR.mkdir(exist_ok=True)
    out = REPORT_DIR / f"uji_sendiri_{datetime.now():%Y%m%d_%H%M}.docx"
    doc.save(out)
    print("\n=== RINGKASAN ===")
    for m, h, t in ringkas:
        print(f"{m}: {h} | target {t}")
    print("Tersimpan:", out)


if __name__ == "__main__":
    main()
