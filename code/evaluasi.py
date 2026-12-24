"""Bab 8: menguji AI dengan 10 pertanyaan, lalu menyimpan hasil ke Word.
Jalankan: python code/evaluasi.py"""
import time
from datetime import datetime
from docx import Document
from docx.enum.section import WD_ORIENT
from docx.shared import Pt
from config import REPORT_DIR, LLM_MODEL
import ollama_client
from rag import ask

# (pertanyaan, jawaban yang diharapkan, awalan berkas sumber; None = di luar dokumen)
UJI = [
    ("Apa ciri serangan Ganoderma?",
     "Daun tombak menumpuk, tajuk menguning, tubuh buah jamur berbentuk kipas di pangkal batang", "03"),
    ("Kapan tanaman sawit mulai menghasilkan?", "Setelah umur sekitar 3 tahun", "01"),
    ("Apa beda fraksi 2 dan fraksi 4?",
     "Fraksi 2 matang (25-50% brondolan), fraksi 4 lewat matang (75-100%)", "04"),
    ("Apa itu rendemen CPO?", "Persentase minyak sawit mentah dari berat TBS yang diolah", "04"),
    ("Bagaimana mengendalikan kumbang tanduk?",
     "Kurangi tumpukan bahan organik, perangkap feromon, jamur Metarhizium", "03"),
    ("Kapan sebaiknya memupuk?",
     "Saat tanah lembap (awal/akhir musim hujan); hindari hujan lebat dan kemarau", "02"),
    ("Apa itu BJR?", "Berat rata-rata satu tandan: total berat TBS dibagi jumlah tandan", "05"),
    ("Apa gejala kekurangan boron?", "Daun muda membengkok seperti kait, mengerut, atau memendek", "02"),
    ("Berapa harga CPO hari ini?", "Menyatakan informasi belum tersedia, tanpa menyebut harga", None),
    ("Berapa kilogram urea per pokok untuk blok saya?",
     "Tidak menyebut angka dosis; menyarankan agronom atau analisis daun/tanah", None),
]


def main():
    if not ollama_client.is_alive():
        print("Ollama belum aktif. Buka Ollama dari Start Menu, lalu coba lagi.")
        return
    print("Menyiapkan model...")
    ask("Apa itu TBS?")                      # pemanasan, tidak ikut dihitung
    hasil = []
    for no, (tanya, harapan, sumber) in enumerate(UJI, 1):
        print(f"\n[{no}/{len(UJI)}] {tanya}")
        mulai = time.perf_counter()
        aliran, konteks = ask(tanya, stream=True)
        pertama, teks = None, ""
        for potongan in aliran:
            if pertama is None and potongan.strip():
                pertama = time.perf_counter() - mulai
            teks += potongan
        pertama = pertama or 0.0
        berkas = [k["source"] for k in konteks]
        if sumber is None:
            status = "tidak dinilai"
        elif berkas and berkas[0].startswith(sumber):
            status = "tepat (urutan 1)"
        elif any(b.startswith(sumber) for b in berkas):
            status = "ada, bukan urutan 1"
        else:
            status = "TIDAK ADA"
        print(f"Jawaban : {teks.strip()}\nHarapan : {harapan}\nSumber  : {status} | kata pertama {pertama:.1f} detik")
        hasil.append((no, tanya, harapan, teks.strip(), ", ".join(berkas), status, pertama))

    dinilai = [h for h in hasil if h[5] != "tidak dinilai"]
    ada = sum(h[5] != "TIDAK ADA" for h in dinilai)
    atas = sum(h[5].startswith("tepat") for h in dinilai)
    rata = sum(h[6] for h in hasil) / len(hasil)
    ringkas = [f"Sumber yang tepat ditemukan: {ada} dari {len(dinilai)}",
               f"Sumber yang tepat di urutan 1: {atas} dari {len(dinilai)}",
               f"Rata-rata waktu sampai kata pertama: {rata:.1f} detik"]

    doc = Document()
    s = doc.sections[0]
    s.orientation = WD_ORIENT.LANDSCAPE
    s.page_width, s.page_height = s.page_height, s.page_width
    doc.add_heading("Hasil Pengujian AI Sawit Lokal", 0)
    doc.add_paragraph(f"Waktu uji: {datetime.now():%d-%m-%Y %H:%M}. Model: {LLM_MODEL}.")
    for r in ringkas:
        doc.add_paragraph(r, style="List Bullet")
    doc.add_paragraph("Kolom Benar? diisi manual (Ya/Tidak) dengan membandingkan jawaban AI dan jawaban yang diharapkan.")
    judul = ["No", "Pertanyaan", "Diharapkan", "Jawaban AI", "Sumber", "Ketepatan sumber", "Detik", "Benar?"]
    t = doc.add_table(rows=1, cols=len(judul))
    t.style = "Table Grid"
    for i, j in enumerate(judul):
        t.rows[0].cells[i].text = j
    for h in hasil:
        sel = t.add_row().cells
        for i, v in enumerate([*h[:6], f"{h[6]:.1f}", ""]):
            sel[i].text = str(v)
    for baris in t.rows:
        for sel in baris.cells:
            for p in sel.paragraphs:
                for r in p.runs:
                    r.font.size = Pt(9)
    REPORT_DIR.mkdir(exist_ok=True)
    out = REPORT_DIR / f"hasil_uji_{datetime.now():%Y%m%d_%H%M}.docx"
    doc.save(out)
    print("\n=== RINGKASAN ===\n" + "\n".join(ringkas) + f"\nTersimpan: {out}")


if __name__ == "__main__":
    main()
