"""
Script CLI utama untuk meng-ingest dataset terproses (data/processed_claims.csv) ke ChromaDB
dan menguji pencarian kemiripan makna (Dense Retrieval RAG).

Contoh penggunaan:
    python build_chromadb.py
    python build_chromadb.py --query "apakah obat herbal bisa menyembuhkan diabetes"
"""

import argparse
import csv
import os
import sys

sys.path.append(r"d:\pip_packages")
from config import OUTPUT_DIR
from utils.vector_store import add_claims_to_chroma, query_similar_claims, get_or_create_collection

PROCESSED_FILE = os.path.join(OUTPUT_DIR, "processed_claims.csv")


def load_processed_data() -> list:
    """Membaca file data/processed_claims.csv."""
    if not os.path.exists(PROCESSED_FILE):
        print(f"Error: File {PROCESSED_FILE} tidak ditemukan. Jalankan 'python preprocess.py' terlebih dahulu!")
        sys.exit(1)

    rows = []
    with open(PROCESSED_FILE, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(row)
            
    return rows


def main():
    parser = argparse.ArgumentParser(
        description="Ingesti Dataset Terproses ke ChromaDB Vector Database (LLM-RAG)"
    )
    parser.add_argument(
        "--query",
        type=str,
        default="",
        help="Pertanyaan / klaim kesehatan untuk menguji similarity search di ChromaDB",
    )
    parser.add_argument(
        "--n_results",
        type=int,
        default=3,
        help="Jumlah hasil rujukan teratas yang ingin ditampilkan (default: 3)",
    )
    args = parser.parse_args()

    # Jika user meminta query spesifik
    if args.query:
        print(f"=== Pencarian Kemiripan Vektor ChromaDB (Query: '{args.query}') ===")
        try:
            results = query_similar_claims(args.query, n_results=args.n_results)
            docs = results.get("documents", [[]])[0]
            metas = results.get("metadatas", [[]])[0]
            distances = results.get("distances", [[]])[0] if "distances" in results else [0]*len(docs)

            if not docs:
                print("Tidak ada hasil yang cocok ditemukan di ChromaDB.")
                return

            for i, (doc, meta, dist) in enumerate(zip(docs, metas, distances), 1):
                clean_doc = doc.encode("ascii", "ignore").decode("ascii") if doc else ""
                print(f"\n[{i}] Skor Jarak Vektor: {dist:.4f}")
                print(f"    Sumber Platform : {meta.get('sumber_platform')} ({meta.get('kanal')})")
                print(f"    Label Verifikasi : {meta.get('label_verifikasi')}")
                print(f"    URL Sumber       : {meta.get('url_sumber')}")
                print(f"    Teks Klaim       : {clean_doc[:300]}...")
        except Exception as e:
            print(f"Gagal melakukan query ChromaDB: {e}")
        return

    # Ingesti standar dataset ke ChromaDB
    print("=== Meng-ingest dataset ke ChromaDB Vector Database ===")
    rows = load_processed_data()
    print(f"Membaca {len(rows)} baris data terproses dari {PROCESSED_FILE}...")
    
    count = add_claims_to_chroma(rows)
    print(f"\nBerhasil menyimpan {count} dokumen ke ChromaDB collection 'kesehatan_claims_db'.")
    
    # Tampilkan total statistik collection
    coll = get_or_create_collection()
    print(f"Total dokumen tersimpan di ChromaDB saat ini: {coll.count()} dokumen.")
    print("\nPetunjuk: Jalankan 'python build_chromadb.py --query \"teks klaim\"' untuk menguji pencarian vektor RAG!")


if __name__ == "__main__":
    main()
