"""Uji tanya-jawab dari terminal. Ketik 'keluar' untuk berhenti."""
import requests
import ollama_client
from rag import ask


def main():
    if not ollama_client.is_alive():
        print("Ollama belum aktif. Buka Ollama dari Start Menu, lalu coba lagi.")
        return
    while True:
        tanya = input("\nPertanyaan: ").strip()
        if tanya.lower() == "keluar":
            break
        if not tanya:
            continue
        try:
            jawaban, sumber = ask(tanya, stream=True)
            print("Jawaban: ", end="", flush=True)
            for teks in jawaban:
                print(teks, end="", flush=True)
            print("\n\nSumber:")
            for s in sumber:
                print(f"- {s['source']} (skor {s['score']:.2f})")
            if not sumber:
                print("- tidak ada dokumen yang cocok")
        except requests.RequestException as e:
            print(f"\nGagal menghubungi Ollama: {e}")


if __name__ == "__main__":
    main()
