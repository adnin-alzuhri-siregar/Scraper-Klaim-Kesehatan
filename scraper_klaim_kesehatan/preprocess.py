"""
Script terpusat untuk Tahap B: Ekstraksi dan Normalisasi Klaim (Data Preprocessing).

Langkah kerja:
1. Menggabungkan seluruh file CSV mentah di folder data/ menjadi data/raw_claims.csv.
2. Melakukan cleaning teks (URL, mention, hashtag), normalisasi bahasa gaul/slang,
   penanganan negasi, dan ekstraksi entitas kesehatan ringan.
3. Menyimpan hasil ke data/processed_claims.csv.
"""

import csv
import os
import glob
from config import OUTPUT_DIR, OUTPUT_COLUMNS
from utils.text_cleaner import (
    basic_clean,
    clean_social_text,
    normalize_slang,
    process_negations,
    extract_medical_entities_light,
)

RAW_MERGED_FILE = os.path.join(OUTPUT_DIR, "raw_claims.csv")
PROCESSED_FILE = os.path.join(OUTPUT_DIR, "processed_claims.csv")

PROCESSED_COLUMNS = [
    "id",
    "sumber_platform",
    "kanal",
    "teks_klaim_mentah",
    "teks_bersih",
    "teks_dengan_negasi",
    "entitas_medis",
    "label_verifikasi",
    "url_sumber",
    "tanggal",
    "waktu_scrape",
]


def merge_raw_csv_files() -> list:
    """Menggabungkan seluruh CSV mentah di folder data/ menjadi satu daftar data unik."""
    all_files = glob.glob(os.path.join(OUTPUT_DIR, "*.csv"))
    # Filter file gabungan itu sendiri agar tidak rekursif
    all_files = [
        f for f in all_files 
        if not f.endswith("raw_claims.csv") and not f.endswith("processed_claims.csv")
    ]
    
    seen_urls = set()
    merged_rows = []

    print(f"=== Menggabungkan {len(all_files)} file CSV mentah ===")
    for filepath in all_files:
        filename = os.path.basename(filepath)
        print(f"  membaca {filename}...")
        try:
            with open(filepath, "r", encoding="utf-8-sig", newline="") as f:
                reader = csv.DictReader(f)
                count = 0
                for row in reader:
                    url = row.get("url_sumber", "")
                    raw_text = row.get("teks_klaim_mentah", "")
                    
                    if not raw_text or not raw_text.strip():
                        continue
                        
                    # Cegah duplikasi berdasarkan URL sumber (jika ada URL)
                    if url and url in seen_urls:
                        continue
                        
                    if url:
                        seen_urls.add(url)
                        
                    merged_rows.append(row)
                    count += 1
                print(f"    -> {count} baris unik didapatkan")
        except Exception as e:
            print(f"    gagal membaca {filename}: {e}")

    # Simpan ke raw_claims.csv
    with open(RAW_MERGED_FILE, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=OUTPUT_COLUMNS)
        writer.writeheader()
        writer.writerows(merged_rows)

    print(f"\nGabungan dataset mentah disimpan ke {RAW_MERGED_FILE} ({len(merged_rows)} total baris).")
    return merged_rows


def process_dataset(rows: list) -> int:
    """Menjalankan pipeline preprocessing lengkap (Tahap B) pada setiap baris data."""
    print("\n=== Memulai Preprocessing & Normalisasi Teks (Tahap B) ===")
    processed_rows = []

    for row in rows:
        raw_text = row.get("teks_klaim_mentah", "")
        
        # 1. Basic Cleaning
        text = basic_clean(raw_text)
        
        # 2. Social Text Cleaning (URL, mention, hashtag)
        text_clean = clean_social_text(text)
        
        # 3. Normalisasi Slang / Kata Tidak Baku
        text_normalized = normalize_slang(text_clean)
        
        # 4. Pengolahan Negasi
        text_negation = process_negations(text_normalized)
        
        # 5. Ekstraksi Entitas Medis Ringan
        entities = extract_medical_entities_light(text_normalized)
        entities_str = ", ".join(entities) if entities else "-"

        processed_row = {
            "id": row.get("id", ""),
            "sumber_platform": row.get("sumber_platform", ""),
            "kanal": row.get("kanal", ""),
            "teks_klaim_mentah": raw_text,
            "teks_bersih": text_normalized,
            "teks_dengan_negasi": text_negation,
            "entitas_medis": entities_str,
            "label_verifikasi": row.get("label_verifikasi", "belum_diverifikasi"),
            "url_sumber": row.get("url_sumber", ""),
            "tanggal": row.get("tanggal", ""),
            "waktu_scrape": row.get("waktu_scrape", ""),
        }
        processed_rows.append(processed_row)

    # Simpan ke processed_claims.csv
    with open(PROCESSED_FILE, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=PROCESSED_COLUMNS)
        writer.writeheader()
        writer.writerows(processed_rows)

    print(f"Preprocessing selesai. {len(processed_rows)} baris disimpan ke {PROCESSED_FILE}.")
    return len(processed_rows)


def run():
    merged_rows = merge_raw_csv_files()
    if merged_rows:
        process_dataset(merged_rows)
    else:
        print("Tidak ada data mentah untuk diproses. Jalankan scraper terlebih dahulu!")


if __name__ == "__main__":
    run()
