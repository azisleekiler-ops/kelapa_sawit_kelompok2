"""Automation 2: buat laporan produksi otomatis (.docx) lengkap grafik + ringkasan AI.
Jalankan: python weekly_report.py   (dijadwalkan dengan cron / Task Scheduler)"""
from datetime import date
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from docx import Document
from docx.shared import Inches
from config import DATA_DIR, REPORT_DIR
import ollama_client
 
 
def ai_summary(table: str) -> str:
    if not ollama_client.is_alive():
        return "(Ringkasan AI tidak tersedia karena Ollama tidak berjalan.)"
    prompt = ("Data produktivitas per blok kebun sawit:\n" + table +
              "\n\nTulis ringkasan eksekutif 1 paragraf dan 3 rekomendasi tindakan, bahasa Indonesia.")
    return ollama_client.chat([{"role": "user", "content": prompt}])
 
 
def tambah_rekomendasi(doc, cur, bulan):
    """Latihan B.5: tiga blok dengan produktivitas terendah, dihitung dari data (bukan oleh AI)."""
    rata = cur.tbs_ton.sum() / cur.luas_ha.sum()
    rata_gano = cur.ganoderma_pct.mean()
    doc.add_heading("Rekomendasi", 1)
    doc.add_paragraph(f"Tiga blok dengan produktivitas terendah pada {bulan}. "
                      f"Rata-rata kebun: {rata:.2f} ton/ha.")
    for r in cur.nsmallest(3, "ton_per_ha").itertuples():
        selisih = (r.ton_per_ha - rata) / rata * 100
        if r.ganoderma_pct > rata_gano:
            saran = "Ganoderma di atas rata-rata kebun, dahulukan sensus pohon sakit."
        else:
            saran = "Ganoderma tidak di atas rata-rata, periksa pemupukan, panen, dan kondisi air."
        doc.add_paragraph(f"Blok {r.blok}: {r.ton_per_ha:.2f} ton/ha ({selisih:+.1f}% dari rata-rata), "
                          f"umur {r.umur_th} tahun, Ganoderma {r.ganoderma_pct:.2f}%. {saran}",
                          style="List Number")


def main():
    REPORT_DIR.mkdir(exist_ok=True)
    df = pd.read_csv(DATA_DIR / "produksi_kebun.csv")
    last = sorted(df.bulan.unique())[-1]
    cur = df[df.bulan == last]
    per_blok = cur[["blok", "umur_th", "tbs_ton", "ton_per_ha", "ganoderma_pct"]]
 
    # grafik tren produksi
    trend = df.groupby("bulan").tbs_ton.sum()
    fig, ax = plt.subplots(figsize=(7, 3))
    trend.plot(ax=ax, marker="o", color="#2e7d32")
    ax.set_ylabel("TBS (ton)"); ax.set_title("Tren produksi bulanan"); ax.grid(alpha=.3)
    plt.xticks(rotation=60, fontsize=7); plt.tight_layout()
    png = REPORT_DIR / "tren.png"; fig.savefig(png, dpi=150); plt.close(fig)
 
    doc = Document()
    doc.add_heading(f"Laporan Produksi Kebun Sawit - {last}", 0)
    doc.add_paragraph(f"Dibuat otomatis pada {date.today():%d-%m-%Y}.")
    doc.add_heading("Ringkasan AI", 1)
    doc.add_paragraph(ai_summary(per_blok.to_string(index=False)))
    doc.add_heading("Tren Produksi", 1)
    doc.add_picture(str(png), width=Inches(6))
    doc.add_heading(f"Data Per Blok ({last})", 1)
    t = doc.add_table(rows=1, cols=len(per_blok.columns)); t.style = "Light Grid Accent 1"
    for i, c in enumerate(per_blok.columns):
        t.rows[0].cells[i].text = c
    for _, r in per_blok.iterrows():
        cells = t.add_row().cells
        for i, v in enumerate(r):
            cells[i].text = str(v)
    tambah_rekomendasi(doc, cur, last)
    out = REPORT_DIR / f"laporan_{last}.docx"
    doc.save(out)
    print("[report] tersimpan:", out)
    return out
 
 
if __name__ == "__main__":
    main()
