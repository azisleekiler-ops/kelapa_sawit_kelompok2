"""Automation 3: REST API agar n8n / aplikasi lain bisa memanggil AI lokal.
Jalankan: uvicorn api:app --port 8000   (dokumentasi otomatis: http://localhost:8000/docs)"""
from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel
from rag import ask
import indexer
import weekly_report
 
app = FastAPI(title="AI Sawit Lokal API")
 
 
class Question(BaseModel):
    question: str
 
 
@app.post("/ask")
def ask_endpoint(body: Question):
    answer, sources = ask(body.question)
    return {"answer": answer,
            "sources": [{"file": s["source"], "score": round(s["score"], 3)} for s in sources]}
 
 
@app.post("/reindex")
def reindex():
    idx = indexer.build_index(verbose=False)
    return {"chunks": len(idx["chunks"])}
 
 
@app.post("/report")
def report():
    return {"file": str(weekly_report.main())}


@app.post("/report/file")
def report_file():
    """Buat laporan lalu kirim berkas .docx-nya (dipakai n8n sebagai lampiran email)."""
    berkas = weekly_report.main()
    return FileResponse(berkas, filename=berkas.name,
                        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document")
