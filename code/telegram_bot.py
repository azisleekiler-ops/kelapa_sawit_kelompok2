"""Bot Telegram untuk AI Sawit Lokal, tanpa n8n dan Docker.
Jalankan: python code/telegram_bot.py   (Ctrl+C untuk berhenti)"""
import getpass
import secrets
import time
import requests
import ollama_client
from rag import ask

API = "https://api.telegram.org"


def panggil(token: str, metode: str, tunggu: int = 20, **data):
    """Panggil Telegram. Pesan error dibuat sendiri supaya token tidak ikut tercetak."""
    try:
        r = requests.post(f"{API}/bot{token}/{metode}", json=data, timeout=tunggu)
        isi = r.json()
    except (requests.RequestException, ValueError):
        raise RuntimeError("tidak bisa menghubungi Telegram, periksa internet") from None
    if not isi.get("ok"):
        raise RuntimeError(f"ditolak Telegram: {isi.get('description', 'tanpa keterangan')}")
    return isi["result"]


def jawab(tanya: str) -> str:
    if not ollama_client.is_alive():
        return "Ollama di komputer belum aktif."
    try:
        jawaban, sumber = ask(tanya)
    except requests.RequestException:
        return "AI sedang bermasalah, coba lagi sebentar."
    berkas = list(dict.fromkeys(s["source"] for s in sumber))
    return jawaban[:3500] + ("\n\nSumber: " + ", ".join(berkas) if berkas else "")


def main():
    token = getpass.getpass("Token bot dari BotFather (tidak akan terlihat): ").strip()
    try:
        bot = panggil(token, "getMe")
        lama = panggil(token, "getUpdates", offset=-1)      # abaikan pesan lama
    except RuntimeError as e:
        print("Gagal:", e)
        return
    offset = lama[-1]["update_id"] + 1 if lama else 0
    kode = f"{secrets.randbelow(900000) + 100000}"
    izin = set()
    print(f"\nBot aktif: @{bot['username']}\nKirim kode ini ke bot untuk membuka akses: {kode}\nCtrl+C untuk berhenti.")
    while True:
        try:
            for u in panggil(token, "getUpdates", tunggu=40, offset=offset, timeout=25):
                offset = u["update_id"] + 1
                pesan = u.get("message") or {}
                teks = (pesan.get("text") or "").strip()
                if not teks or pesan["chat"]["type"] != "private":
                    continue
                chat = pesan["chat"]["id"]
                if chat not in izin:
                    if teks == kode:
                        izin.add(chat)
                        kode = f"{secrets.randbelow(900000) + 100000}"
                        balas = "Akses dibuka. Silakan bertanya tentang kelapa sawit."
                        print(f"[bot] akses dibuka. Kode untuk orang berikutnya: {kode}")
                    else:
                        balas = "Kirim kode akses yang tampil di komputer."
                elif teks == "/start":
                    balas = "Silakan bertanya tentang kelapa sawit."
                else:
                    print("[bot] pertanyaan:", teks)
                    panggil(token, "sendChatAction", chat_id=chat, action="typing")
                    balas = jawab(teks)
                panggil(token, "sendMessage", chat_id=chat, text=balas)
        except RuntimeError as e:
            print("[bot]", e, "- dicoba lagi 5 detik lagi")
            time.sleep(5)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nBot dihentikan.")
