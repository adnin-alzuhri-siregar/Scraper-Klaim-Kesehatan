"""
Server Aplikasi Web Chatbot Verifikasi Klaim Kesehatan (WhatsApp UI Theme).

Menyediakan interface web RAG Chatbot bertema WhatsApp Web untuk menguji
klasifikasi risiko dan kontekstualisasi klaim kesehatan berbasis LLM-RAG.
"""

import sys
import os
from flask import Flask, render_template, request, jsonify

# Tambahkan path root agar bisa mengimpor rag_system
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from rag_system import RAGSystem

app = Flask(__name__, template_folder="templates")
rag = RAGSystem()


@app.route("/")
def index():
    """Halaman utama WhatsApp Chatbot UI."""
    return render_template("index.html")


@app.route("/api/analyze", methods=["POST"])
def api_analyze():
    """Endpoint API untuk memproses klaim dari frontend Chatbot UI."""
    data = request.get_json(silent=True) or {}
    claim = data.get("claim", "")
    
    if not claim or not claim.strip():
        return jsonify({"error": "Pesan klaim tidak boleh kosong."}), 400

    result = rag.analyze_claim(claim)
    return jsonify(result)


@app.route("/api/quick_claims", methods=["GET"])
def api_quick_claims():
    """Mendapatkan daftar klaim populer untuk pengujian cepat."""
    sample_claims = [
        "Apakah obat herbal bisa menyembuhkan diabetes tanpa cuci darah?",
        "Vaksin covid-19 menyebabkan serangan jantung dan kematian pendaki gunung",
        "Suplemen vitamin B6 ditarik dari peredaran karena berbahaya",
        "Pemanis buatan aspartam aman dikonsumsi menurut BPOM",
    ]
    return jsonify({"quick_claims": sample_claims})


if __name__ == "__main__":
    print("==================================================================")
    print("=== Aplikasi Chatbot RAG Kesehatan (WhatsApp UI) Berjalan! ===")
    print("[URL] Buka di Browser Anda: http://127.0.0.1:5000")
    print("==================================================================")
    app.run(host="127.0.0.1", port=5000, debug=True)
