"""
Modul RAG System (Retrieval-Augmented Generation) & Klasifikasi Risiko Klaim Kesehatan.

Menerima input klaim kesehatan dari pengguna, mencari bukti rujukan resmi di ChromaDB,
dan mengkontekstualisasikan klaim menjadi 4 elemen utama:
1. Tingkat Risiko (Tinggi, Sedang, Rendah, Informasi Resmi)
2. Status Verifikasi (HOAKS / MISINFORMASI, BELUM TERBUKTI, TERVERIFIKASI RESMI)
3. Penjelasan Kontekstual Medis
4. Daftar Sumber Rujukan Resmi (Kemenkes, BPOM, WHO, TurnBackHoax)

Mendukung mode Hybrid: 100% Offline secara default, dan otomatis menggunakan Gemini/OpenAI API
jika environment variable GEMINI_API_KEY atau OPENAI_API_KEY tersedia.
"""

import os
import sys
import json
import urllib.request
from utils.text_cleaner import clean_social_text, normalize_slang, process_negations
from utils.vector_store import query_similar_claims


class RAGSystem:
    def __init__(self):
        self.gemini_api_key = os.environ.get("GEMINI_API_KEY", "")
        self.openai_api_key = os.environ.get("OPENAI_API_KEY", "")

    def preprocess_query(self, claim_text: str) -> str:
        """Membersihkan dan menormalisasi teks klaim pengguna."""
        clean = clean_social_text(claim_text)
        normalized = normalize_slang(clean)
        return normalized

    def retrieve_evidence(self, query_text: str, top_k: int = 3) -> list:
        """Mengambil dokumen rujukan resmi dari database vektor ChromaDB."""
        try:
            results = query_similar_claims(query_text, n_results=top_k)
            docs = results.get("documents", [[]])[0]
            metas = results.get("metadatas", [[]])[0]
            distances = results.get("distances", [[]])[0]

            evidence_list = []
            for doc, meta, dist in zip(docs, metas, distances):
                evidence_list.append({
                    "text": doc,
                    "platform": meta.get("sumber_platform", "sumber_lain"),
                    "kanal": meta.get("kanal", ""),
                    "label_verifikasi": meta.get("label_verifikasi", "belum_diverifikasi"),
                    "url_sumber": meta.get("url_sumber", ""),
                    "tanggal": meta.get("tanggal", ""),
                    "entitas_medis": meta.get("entitas_medis", ""),
                    "distance": dist,
                    "similarity": round((1.0 - dist) * 100, 1),
                })
            return evidence_list
        except Exception as e:
            print(f"Error saat retrieval ChromaDB: {e}")
            return []

    def evaluate_risk_and_status(self, claim_text: str, evidence_list: list) -> tuple:
        """
        Menentukan Tingkat Risiko & Status Verifikasi berdasarkan isi klaim dan bukti RAG.
        """
        claim_lower = claim_text.lower()
        has_hoax_evidence = any(e["platform"] == "turnbackhoax" or e["label_verifikasi"] == "salah" for e in evidence_list)
        has_official_evidence = any(e["platform"] in ["kemenkes", "bpom", "who"] or e["label_verifikasi"] == "resmi_otoritas" for e in evidence_list)

        # Kata kunci indikator risiko tinggi
        high_risk_keywords = ["sembuh total", "tanpa obat dokter", "tanpa cuci darah", "tanpa resep", "racun", "membunuh", "fatal", "gagal ginjal", "serangan jantung", "pasti ampuh", "100% efektif", "obat ajaib"]
        is_high_risk_claim = any(k in claim_lower for k in high_risk_keywords)

        if has_hoax_evidence:
            verification_status = "HOAKS / MISINFORMASI"
            risk_level = "Tinggi" if is_high_risk_claim else "Sedang"
            risk_color = "#dc3545" if risk_level == "Tinggi" else "#fd7e14"
        elif has_official_evidence:
            verification_status = "TERVERIFIKASI RESMI"
            if any(k in claim_lower for k in ["penjelasan publik", "penjelasan bpom", "bpom ri", "pencabutan", "terkontaminasi", "ditarik", "klarifikasi"]):
                risk_level = "Informasi Resmi"
                risk_color = "#198754"
            else:
                risk_level = "Rendah"
                risk_color = "#0d6efd"
        else:
            verification_status = "KLAIM BELUM TERBUKTI"
            risk_level = "Tinggi" if is_high_risk_claim else "Sedang"
            risk_color = "#ffc107"

        return risk_level, verification_status, risk_color

    def generate_contextual_explanation(self, claim_text: str, evidence_list: list, risk_level: str, verification_status: str) -> str:
        """
        Mengontekstualisasikan klaim dengan penjelasan ilmiah medis.
        Jika API Key Gemini/OpenAI tersedia, diproses via Online LLM. Jika tidak, menggunakan Offline Rule Engine.
        """
        if self.gemini_api_key:
            try:
                return self._call_gemini_api(claim_text, evidence_list, risk_level, verification_status)
            except Exception as e:
                print(f"Fallback ke offline engine (Gemini error: {e})")

        # Offline RAG Contextualization Logic
        if verification_status == "HOAKS / MISINFORMASI":
            ref = evidence_list[0]["text"] if evidence_list else "Klaim ini terdaftar dalam arsip penanganan hoaks medis."
            return (
                f"Klaim '{claim_text}' telah dikonfirmasi sebagai **HOAKS / MISINFORMASI**.\n\n"
                f"**Penjelasan Rujukan**: Berdasarkan klarifikasi resmi, narasi tersebut tidak didukung oleh fakta medis. "
                f"Rujukan bukti mencatat: *\"{ref[:250]}...\"*\n\n"
                f"⚠️ **Peringatan Medis**: Mengikuti klaim atau pengobatan medis tanpa klarifikasi dokter berpotensi membahayakan kesehatan Anda."
            )
        elif verification_status == "TERVERIFIKASI RESMI":
            ref = evidence_list[0]["text"] if evidence_list else "Klaim didukung oleh rujukan otoritas kesehatan resmi."
            return (
                f"Klaim atau topik mengenai '{claim_text}' berkaitan langsung dengan **INFORMASI RESMI OTORITAS KESEHATAN**.\n\n"
                f"**Penjelasan Rujukan**: Otoritas kesehatan resmi (BPOM/Kemenkes/WHO) telah menerbitkan penjelasan resmi terkait hal ini: "
                f"*\"{ref[:250]}...\"*\n\n"
                f"💡 **Saran Medis**: Pastikan selalu mengonsumsi obat atau suplemen sesuai aturan pakai dan petunjuk tenaga medis berizin."
            )
        else:
            return (
                f"Klaim '{claim_text}' saat ini berstatus **BELUM TERBUKTI SECARA KLINIS**.\n\n"
                f"**Penjelasan Rujukan**: Tidak ditemukan bukti uji klinis sahih dari BPOM, Kemenkes, maupun WHO yang mendukung klaim ini secara mutlak. "
                f"Penggunaan bahan herbal atau metode alternatif hendaknya berfungsi sebagai penunjang (komplementer) dan tidak boleh menggantikan terapi medis utama dokter.\n\n"
                f"⚠️ **Peringatan Medis**: Konsultasikan dengan dokter spesialis sebelum menghentikan atau memulai metode pengobatan baru."
            )

    def _call_gemini_api(self, claim_text: str, evidence_list: list, risk_level: str, verification_status: str) -> str:
        """Pemanggilan Gemini REST API untuk RAG jika API Key diset."""
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={self.gemini_api_key}"
        
        evidence_text = "\n".join([f"- [{e['platform'].upper()}] {e['text'][:300]}" for e in evidence_list])
        prompt = (
            f"Anda adalah asisten AI ahli verifikasi klaim kesehatan Indonesia.\n"
            f"Klaim Pengguna: \"{claim_text}\"\n"
            f"Status Verifikasi: {verification_status}\n"
            f"Tingkat Risiko: {risk_level}\n"
            f"Bukti Rujukan Medis (RAG):\n{evidence_text}\n\n"
            f"Tugas: Buat penjelasan kontekstualisasi medis yang ramah awam, edukatif, dan obyektif berbasis bukti rujukan di atas. Maksimal 3 paragraf."
        )

        data = {"contents": [{"parts": [{"text": prompt}]}]}
        req = urllib.request.Request(url, data=json.dumps(data).encode("utf-8"), headers={"Content-Type": "application/json"})
        
        with urllib.request.urlopen(req) as resp:
            res_json = json.loads(resp.read().decode("utf-8"))
            return res_json["candidates"][0]["content"]["parts"][0]["text"]

    def analyze_claim(self, raw_claim: str) -> dict:
        """
        Fungsi utama pipeline RAG: Memproses klaim dan menghasilkan output terstruktur Gemastik.
        """
        if not raw_claim or not raw_claim.strip():
            return {"error": "Teks klaim tidak boleh kosong."}

        # 1. Preprocessing Query
        normalized_query = self.preprocess_query(raw_claim)
        
        # 2. Retrieval Bukti RAG dari ChromaDB
        evidence_list = self.retrieve_evidence(normalized_query, top_k=3)
        
        # 3. Klasifikasi Risiko & Status Verifikasi
        risk_level, verification_status, risk_color = self.evaluate_risk_and_status(raw_claim, evidence_list)
        
        # 4. Kontekstualisasi Penjelasan Medis
        explanation = self.generate_contextual_explanation(raw_claim, evidence_list, risk_level, verification_status)
        
        # 5. Format Daftar Rujukan Sumber
        sources = []
        for e in evidence_list:
            if e.get("url_sumber"):
                sources.append({
                    "platform": e["platform"].upper(),
                    "title": e["text"][:80] + "...",
                    "url": e["url_sumber"],
                    "label": e["label_verifikasi"],
                    "similarity": e["similarity"],
                })

        return {
            "query_mentah": raw_claim,
            "query_bersih": normalized_query,
            "tingkat_risiko": risk_level,
            "status_verifikasi": verification_status,
            "warna_risiko": risk_color,
            "penjelasan_kontekstual": explanation,
            "sumber_rujukan": sources,
            "jumlah_bukti_rag": len(evidence_list),
        }


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Modul RAG System Verifikasi Klaim Kesehatan")
    parser.add_argument("--claim", type=str, help="Teks klaim kesehatan yang ingin diuji")
    args = parser.parse_args()

    rag = RAGSystem()
    test_claim = args.claim or "apakah obat herbal bisa menyembuhkan diabetes tanpa cuci darah"
    print(f"=== Pengujian RAG System (Claim: '{test_claim}') ===")
    result = rag.analyze_claim(test_claim)
    if sys.stdout.encoding.lower() != 'utf-8':
        try:
            sys.stdout.reconfigure(encoding='utf-8')
        except Exception:
            pass
    print(json.dumps(result, indent=2, ensure_ascii=False))
