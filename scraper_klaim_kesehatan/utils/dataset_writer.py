"""
Utility untuk menulis baris data ke file CSV dengan skema seragam,
dan menghindari duplikasi berdasarkan URL sumber.
"""

import csv
import os
import uuid
from datetime import datetime, timezone

import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import OUTPUT_COLUMNS


def _load_existing_urls(filepath: str) -> set:
    """Baca URL yang sudah pernah disimpan, supaya scraper bisa dijalankan
    berkali-kali (resume) tanpa duplikasi data."""
    existing = set()
    if os.path.exists(filepath):
        with open(filepath, "r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                if row.get("url_sumber"):
                    existing.add(row["url_sumber"])
    return existing


def init_csv(filepath: str) -> None:
    """Buat file CSV dengan header jika belum ada."""
    if not os.path.exists(filepath):
        with open(filepath, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=OUTPUT_COLUMNS)
            writer.writeheader()


def append_row(
    filepath: str,
    sumber_platform: str,
    kanal: str,
    teks_klaim_mentah: str,
    url_sumber: str,
    label_verifikasi: str = "belum_diverifikasi",
    tanggal: str = "",
) -> bool:
    """Tambahkan satu baris data ke CSV. Mengembalikan True kalau baris
    baru ditambahkan, False kalau dilewati (duplikat atau teks kosong)."""

    if not teks_klaim_mentah or not teks_klaim_mentah.strip():
        return False

    init_csv(filepath)
    existing_urls = _load_existing_urls(filepath)
    if url_sumber in existing_urls:
        return False

    row = {
        "id": str(uuid.uuid4())[:8],
        "sumber_platform": sumber_platform,
        "kanal": kanal,
        "teks_klaim_mentah": teks_klaim_mentah.strip(),
        "label_verifikasi": label_verifikasi,
        "url_sumber": url_sumber,
        "tanggal": tanggal,
        "waktu_scrape": datetime.now(timezone.utc).isoformat(),
    }

    with open(filepath, "a", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=OUTPUT_COLUMNS)
        writer.writerow(row)

    return True
