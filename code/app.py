"""Antarmuka web: Chatbot + Dashboard + Kelola Pengetahuan.  Jalankan: streamlit run app.py"""
import pandas as pd
import plotly.express as px
import streamlit as st
from config import KB_DIR, DATA_DIR, LLM_MODEL
import ollama_client
import indexer
from rag import ask
 
st.set_page_config(page_title="AI Sawit Lokal", page_icon="🌴", layout="wide")
 
 
@st.cache_data
def load_data() -> pd.DataFrame:
    return pd.read_csv(DATA_DIR / "produksi_kebun.csv")
 
 
# ---------- Sidebar ----------
st.sidebar.title("🌴 AI Sawit Lokal")
menu = st.sidebar.radio("Menu", ["💬 Tanya AI", "📊 Dashboard", "📚 Basis Pengetahuan"])
alive = ollama_client.is_alive()
st.sidebar.markdown(f"Status Ollama: {'🟢 aktif' if alive else '🔴 mati'}")
st.sidebar.caption(f"Model: {LLM_MODEL} (berjalan lokal)")
 
# ---------- 1. Chat ----------
if menu == "💬 Tanya AI":
    st.header("Tanya Asisten Sawit")
    st.session_state.setdefault("history", [])
    for m in st.session_state.history:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])
            if m.get("sources"):
                with st.expander("Sumber rujukan"):
                    for s in m["sources"]:
                        st.caption(f"{s['source']} · skor {s['score']:.2f}")
                        st.write(s["text"])
 
    q = st.chat_input("Contoh: Apa ciri serangan Ganoderma?")
    if q:
        if not alive:
            st.error("Ollama belum berjalan. Buka Ollama dari Start Menu.")
            st.stop()
        st.chat_message("user").markdown(q)
        hist = [{"role": m["role"], "content": m["content"]} for m in st.session_state.history]
        with st.chat_message("assistant"):
            stream, srcs = ask(q, history=hist, stream=True)
            answer = st.write_stream(stream)
            with st.expander("Sumber rujukan"):
                for s in srcs:
                    st.caption(f"{s['source']} · skor {s['score']:.2f}")
                    st.write(s["text"])
        st.session_state.history += [{"role": "user", "content": q},
                                     {"role": "assistant", "content": answer, "sources": srcs}]
 
# ---------- 2. Dashboard ----------
elif menu == "📊 Dashboard":
    st.header("Dashboard Produksi Kebun")
    df = load_data()
    blok = st.multiselect("Filter blok", sorted(df.blok.unique()), default=sorted(df.blok.unique()))
    if not blok:
        st.info("Pilih minimal satu blok.")
        st.stop()
    d = df[df.blok.isin(blok)]
 
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total TBS (ton)", f"{d.tbs_ton.sum():,.0f}")
    c2.metric("Rata-rata ton/ha/bulan", f"{d.ton_per_ha.mean():.2f}")
    c3.metric("Blok terbaik", d.groupby("blok").ton_per_ha.mean().idxmax())
    c4.metric("Rata-rata Ganoderma (%)", f"{d.ganoderma_pct.mean():.2f}")
 
    monthly = d.groupby("bulan", as_index=False).tbs_ton.sum()
    st.plotly_chart(px.line(monthly, x="bulan", y="tbs_ton", markers=True,
                            title="Produksi TBS per bulan (ton)"), width="stretch")
    a, b = st.columns(2)
    a.plotly_chart(px.bar(d.groupby("blok", as_index=False).ton_per_ha.mean(),
                          x="blok", y="ton_per_ha", title="Produktivitas rata-rata per blok"),
                   width="stretch")
    b.plotly_chart(px.scatter(d, x="curah_hujan_mm", y="ton_per_ha", color="blok",
                              title="Curah hujan vs produktivitas"), width="stretch")
 
    # Latihan B.4: persentase Ganoderma per blok sepanjang waktu
    st.plotly_chart(px.line(d, x="bulan", y="ganoderma_pct", color="blok", markers=True,
                            title="Persentase Ganoderma per blok (%)",
                            labels={"ganoderma_pct": "Ganoderma (%)", "bulan": "Bulan", "blok": "Blok"}),
                    width="stretch")

    if st.button("🤖 Minta AI menjelaskan data ini"):
        if not alive:
            st.error("Ollama belum berjalan.")
        else:
            ringkas = d.groupby("blok").agg(umur=("umur_th", "max"), ton_ha=("ton_per_ha", "mean"),
                                            ganoderma=("ganoderma_pct", "mean")).round(2).to_string()
            prompt = ("Berikut ringkasan produktivitas per blok kebun sawit:\n" + ringkas +
                      "\n\nBuat 3 temuan penting dan 2 rekomendasi tindakan, singkat, bahasa Indonesia.")
            st.write_stream(ollama_client.chat([{"role": "user", "content": prompt}], stream=True))
 
# ---------- 3. Basis Pengetahuan ----------
else:
    st.header("Kelola Basis Pengetahuan")
    for f in sorted([*KB_DIR.glob("*.md"), *KB_DIR.glob("*.txt")]):
        st.write(f"📄 {f.name}  ({f.stat().st_size} byte)")
    up = st.file_uploader("Tambah dokumen (.md / .txt)", type=["md", "txt"])
    if up:
        (KB_DIR / up.name).write_bytes(up.getvalue())
        st.success(f"{up.name} disimpan.")
    if st.button("🔄 Perbarui indeks"):
        if not alive:
            st.error("Ollama belum berjalan.")
        else:
            with st.spinner("Membuat embedding..."):
                idx = indexer.build_index(verbose=False)
            st.success(f"Selesai. Total {len(idx['chunks'])} potongan teks terindeks.")
