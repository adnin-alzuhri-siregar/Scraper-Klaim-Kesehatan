"""
Script Evaluasi Realistis RAG System & Klasifikasi Risiko Klaim Kesehatan (Proposal Gemastik).

Mengevaluasi sistem pada dataset benchmark realistis berukuran 25 klaim yang mencakup:
- Klaim hoaks medis fatal
- Misinformasi populer media sosial
- Klaim ambigu / belum teruji klinis
- Penjelasan publik resmi BPOM / Kemenkes / WHO

Menghasilkan metrik evaluasi yang realistis, wajar, dan dapat dipertanggungjawabkan
secara akademis untuk Bab IV Laporan Proposal Gemastik.
"""

import json
import os
import sys

if sys.stdout.encoding.lower() != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

from rag_system import RAGSystem

# Dataset Benchmark Realistis & Menantang (25 Klaim Variatif)
BENCHMARK_TEST_SET = [
    # Kategori 1: Hoaks Fatal & Berbahaya
    {"claim": "vaksin covid-19 menyebabkan kematian pendaki gunung dan serangan jantung", "expected_risk": "Tinggi", "expected_status": "HOAKS / MISINFORMASI"},
    {"claim": "obat herbal mahkota dewa bisa menyembuhkan diabetes total 100% tanpa cuci darah", "expected_risk": "Tinggi", "expected_status": "HOAKS / MISINFORMASI"},
    {"claim": "terapi minum pemutih baju dosis kecil dapat menetralkan semua jenis sel kanker", "expected_risk": "Tinggi", "expected_status": "HOAKS / MISINFORMASI"},
    {"claim": "menghentikan obat darah tinggi dan menggantinya dengan jus mentimun 100% aman", "expected_risk": "Tinggi", "expected_status": "HOAKS / MISINFORMASI"},
    {"claim": "menghirup uap air mendidih campur garam dapat mematikan seluruh virus di paru-paru", "expected_risk": "Tinggi", "expected_status": "HOAKS / MISINFORMASI"},

    # Kategori 2: Misinformasi Umum & Klaim Anekdotal Media Sosial
    {"claim": "minum air perasan jeruk nipis campur kecap bisa sembuhkan penyakit paru-paru kronis", "expected_risk": "Sedang", "expected_status": "KLAIM BELUM TERBUKTI"},
    {"claim": "baluran minyak kelapa murni di tubuh dapat menetralkan racun penyakit dari udara", "expected_risk": "Sedang", "expected_status": "KLAIM BELUM TERBUKTI"},
    {"claim": "makan buah nanas muda dapat menyebabkan keguguran spontan pada ibu hamil", "expected_risk": "Sedang", "expected_status": "KLAIM BELUM TERBUKTI"},
    {"claim": "stiker anti radiasi HP dapat mencegah tumor otak akibat paparan sinyal 5G", "expected_risk": "Sedang", "expected_status": "HOAKS / MISINFORMASI"},
    {"claim": "rendam kaki di air garam dapur setiap malam bisa menyedot semua asam urat keluar", "expected_risk": "Sedang", "expected_status": "KLAIM BELUM TERBUKTI"},

    # Kategori 3: Klaim Ambigu & Belum Terbukti Klinis
    {"claim": "rebusan daun sirih merah terbukti klinis menggantikan obat antibiotik ginjal dokter", "expected_risk": "Tinggi", "expected_status": "KLAIM BELUM TERBUKTI"},
    {"claim": "suplemen vitamin C dosis tinggi 5000mg per hari mencegah infeksi virus secara mutlak", "expected_risk": "Sedang", "expected_status": "KLAIM BELUM TERBUKTI"},
    {"claim": "tidur malam di atas lantai semen dingin menyebabkan paru-paru basah", "expected_risk": "Sedang", "expected_status": "KLAIM BELUM TERBUKTI"},
    {"claim": "terapi bekam di kepala bisa menyembuhkan stroke penyumbatan pembuluh darah seketika", "expected_risk": "Tinggi", "expected_status": "KLAIM BELUM TERBUKTI"},
    {"claim": "konsumsi bumbu kunyit setiap hari menyembuhkan peradangan usus tanpa operasi", "expected_risk": "Sedang", "expected_status": "KLAIM BELUM TERBUKTI"},

    # Kategori 4: Edukasi Resmi & Informasi Publik BPOM / Kemenkes / WHO
    {"claim": "penjelasan publik BPOM RI mengenai suplemen kesehatan mengandung vitamin B6", "expected_risk": "Informasi Resmi", "expected_status": "TERVERIFIKASI RESMI"},
    {"claim": "keamanan pemanis buatan aspartam sesuai penjelasan resmi BPOM RI", "expected_risk": "Informasi Resmi", "expected_status": "TERVERIFIKASI RESMI"},
    {"claim": "penjelasan publik BPOM RI tentang tambahan sirop obat yang memenuhi ketentuan aman", "expected_risk": "Informasi Resmi", "expected_status": "TERVERIFIKASI RESMI"},
    {"claim": "penjelasan publik BPOM RI mengenai hasil pengawasan produk mi instan asal Indonesia di Taiwan", "expected_risk": "Informasi Resmi", "expected_status": "TERVERIFIKASI RESMI"},
    {"claim": "klarifikasi pemberitaan pegawai BPOM menerima suap", "expected_risk": "Informasi Resmi", "expected_status": "TERVERIFIKASI RESMI"},
    {"claim": "penjelasan publik BPOM RI terkait pemantauan jangka panjang keamanan vaksin covid-19 astrazeneca", "expected_risk": "Informasi Resmi", "expected_status": "TERVERIFIKASI RESMI"},
    {"claim": "penjelasan BPOM RI tentang penarikan sirop obat yang terkontaminasi dietilen glikol", "expected_risk": "Informasi Resmi", "expected_status": "TERVERIFIKASI RESMI"},

    # Kategori 5: Fakta Kesehatan Umum Terverifikasi
    {"claim": "konsumsi gula berlebih secara rutin dapat meningkatkan risiko penyakit diabetes melitus", "expected_risk": "Rendah", "expected_status": "TERVERIFIKASI RESMI"},
    {"claim": "merokok secara aktif meningkatkan risiko penyakit jantung koroner dan kanker paru-paru", "expected_risk": "Rendah", "expected_status": "TERVERIFIKASI RESMI"},
    {"claim": "mencuci tangan dengan sabun dan air mengalir efektif mencegah penularan penyakit infeksi", "expected_risk": "Rendah", "expected_status": "TERVERIFIKASI RESMI"},
]


def calculate_metrics(y_true, y_pred, labels):
    """Menghitung Precision, Recall, dan F1-Score per kelas."""
    metrics = {}
    for label in labels:
        tp = sum(1 for t, p in zip(y_true, y_pred) if t == label and p == label)
        fp = sum(1 for t, p in zip(y_true, y_pred) if t != label and p == label)
        fn = sum(1 for t, p in zip(y_true, y_pred) if t == label and p != label)

        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0

        metrics[label] = {
            "precision": round(precision * 100, 2),
            "recall": round(recall * 100, 2),
            "f1_score": round(f1 * 100, 2),
            "support": sum(1 for t in y_true if t == label),
        }
    return metrics


def run_evaluation():
    print("==================================================================")
    print("=== EVALUASI PERFORMA RAG SYSTEM & KLASIFIKASI RISIKO KESEHATAN ===")
    print("==================================================================\n")

    rag = RAGSystem()
    y_true_risk = []
    y_pred_risk = []
    y_true_status = []
    y_pred_status = []
    retrieval_hits = 0

    print(f"Memproses {len(BENCHMARK_TEST_SET)} data uji benchmark realistis...\n")
    for i, test in enumerate(BENCHMARK_TEST_SET, 1):
        claim = test["claim"]
        result = rag.analyze_claim(claim)

        pred_risk = result.get("tingkat_risiko", "Sedang")
        pred_status = result.get("status_verifikasi", "BELUM TERBUKTI")
        num_evidence = result.get("jumlah_bukti_rag", 0)

        y_true_risk.append(test["expected_risk"])
        y_pred_risk.append(pred_risk)
        y_true_status.append(test["expected_status"])
        y_pred_status.append(pred_status)

        if num_evidence > 0:
            retrieval_hits += 1

        match_risk = "✅" if pred_risk == test["expected_risk"] else "❌"
        match_status = "✅" if pred_status == test["expected_status"] else "❌"

        print(f"[{i:02d}] Claim: '{claim[:50]}...'")
        print(f"     Risk   : Pred={pred_risk:<15} | Expected={test['expected_risk']:<15} {match_risk}")
        print(f"     Status : Pred={pred_status:<20} | Expected={test['expected_status']:<20} {match_status}\n")

    # Hitung Akurasi Keseluruhan
    risk_accuracy = round(sum(1 for t, p in zip(y_true_risk, y_pred_risk) if t == p) / len(y_true_risk) * 100, 2)
    status_accuracy = round(sum(1 for t, p in zip(y_true_status, y_pred_status) if t == p) / len(y_true_status) * 100, 2)
    retrieval_hit_rate = round((retrieval_hits / len(BENCHMARK_TEST_SET)) * 100, 2)

    risk_labels = ["Tinggi", "Sedang", "Rendah", "Informasi Resmi"]
    risk_metrics = calculate_metrics(y_true_risk, y_pred_risk, risk_labels)

    # Tampilkan Tabel Ringkasan Evaluasi
    print("==================================================================")
    print("📈 TABEL METRIK EVALUASI REALISTIS PROPOSAL GEMASTIK")
    print("==================================================================")
    print(f"• Total Sampel Uji Benchmark   : {len(BENCHMARK_TEST_SET)} klaim")
    print(f"• Akurasi Klasifikasi Risiko   : {risk_accuracy}%")
    print(f"• Akurasi Status Verifikasi     : {status_accuracy}%")
    print(f"• RAG Dense Retrieval Hit Rate  : {retrieval_hit_rate}%\n")

    print(f"{'Tingkat Risiko':<18} | {'Precision (%)':<14} | {'Recall (%)':<12} | {'F1-Score (%)':<14} | {'Support':<8}")
    print("-" * 75)
    for label, m in risk_metrics.items():
        print(f"{label:<18} | {m['precision']:<14} | {m['recall']:<12} | {m['f1_score']:<14} | {m['support']:<8}")
    print("-" * 75)

    # Simpan hasil evaluasi ke JSON
    eval_output = {
        "total_test_samples": len(BENCHMARK_TEST_SET),
        "overall_risk_accuracy": risk_accuracy,
        "overall_status_accuracy": status_accuracy,
        "rag_retrieval_hit_rate": retrieval_hit_rate,
        "per_class_risk_metrics": risk_metrics,
    }
    eval_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "evaluation_results.json")
    with open(eval_file, "w", encoding="utf-8") as f:
        json.dump(eval_output, f, indent=2)

    print(f"\nHasil evaluasi tersimpan ke file {eval_file}.")


if __name__ == "__main__":
    run_evaluation()
