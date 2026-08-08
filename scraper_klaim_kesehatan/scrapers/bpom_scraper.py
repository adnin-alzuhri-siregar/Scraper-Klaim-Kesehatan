"""
Scraper untuk Penjelasan Publik dan Klarifikasi Resmi BPOM RI (Badan Pengawas Obat dan Makanan).

Mengumpulkan klarifikasi keamanan obat, makanan, suplemen, serta dokumentasi hoaks
langsung dari otoritas pengawas obat dan makanan nasional.
"""

import re
import sys
import time
import os
import requests
import urllib3
from bs4 import BeautifulSoup

# Matikan peringatan InsecureRequestWarning untuk sertifikat SSL lokal BPOM
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import (
    BPOM_BASE_URL,
    BPOM_MAX_PAGES,
    BPOM_OUTPUT_FILE,
    REQUEST_DELAY_SECONDS,
    DEFAULT_HEADERS,
)
from utils.dataset_writer import append_row
from utils.text_cleaner import basic_clean, looks_like_health_claim


def get_article_links(max_pages: int) -> list:
    """Mengumpulkan URL Penjelasan Publik / Berita dari BPOM RI."""
    links = set()
    for page_num in range(1, max_pages + 1):
        url = f"{BPOM_BASE_URL}/penjelasan-publik?page={page_num}"
        print(f"[list] membuka {url}")
        try:
            resp = requests.get(url, headers=DEFAULT_HEADERS, timeout=20, verify=False)
            if resp.status_code == 404:
                url = f"{BPOM_BASE_URL}/berita?page={page_num}"
                resp = requests.get(url, headers=DEFAULT_HEADERS, timeout=20, verify=False)
            resp.raise_for_status()
        except requests.RequestException as e:
            print(f"  gagal load listing BPOM: {e}")
            break

        soup = BeautifulSoup(resp.text, "html.parser")
        page_links = set()
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if "/penjelasan-publik/" in href or "/berita/" in href or "/klarifikasi/" in href:
                full_url = href if href.startswith("http") else f"{BPOM_BASE_URL}{href}"
                page_links.add(full_url)

        if not page_links:
            print(f"[list] halaman {page_num} kosong, berhenti paginasi")
            break

        links.update(page_links)
        time.sleep(REQUEST_DELAY_SECONDS)

    return sorted(links)


def parse_article(url: str) -> dict:
    """Mengekstrak judul, klarifikasi obat/makanan, dan tanggal dari halaman BPOM."""
    resp = requests.get(url, headers=DEFAULT_HEADERS, timeout=20, verify=False)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    title_tag = soup.find("h1") or soup.find("h2", class_=re.compile(r"title|head", re.I))
    title = basic_clean(title_tag.get_text()) if title_tag else ""

    paragraphs = soup.find_all("p")
    p_texts = [basic_clean(p.get_text()) for p in paragraphs if basic_clean(p.get_text())]
    body_text = " ".join(p_texts[:5])

    time_tag = soup.find("time") or soup.find(class_=re.compile(r"date|time|published", re.I))
    tanggal = basic_clean(time_tag.get_text()) if time_tag else ""

    return {
        "title": title,
        "content": body_text or title,
        "tanggal": tanggal,
    }


def run():
    print("=== Mengumpulkan Penjelasan Publik & Klarifikasi BPOM RI ===")
    links = get_article_links(BPOM_MAX_PAGES)
    print(f"Ditemukan {len(links)} dokumen klarifikasi BPOM.")

    saved = 0
    for i, url in enumerate(links, 1):
        print(f"[{i}/{len(links)}] {url}")
        try:
            data = parse_article(url)
        except Exception as e:
            print(f"  gagal parse dokumen BPOM: {e}")
            continue

        text_to_save = data["content"] if len(data["content"]) > len(data["title"]) else data["title"]

        if looks_like_health_claim(text_to_save):
            added = append_row(
                filepath=BPOM_OUTPUT_FILE,
                sumber_platform="bpom",
                kanal="penjelasan_publik",
                teks_klaim_mentah=text_to_save,
                url_sumber=url,
                label_verifikasi="resmi_otoritas",
                tanggal=data["tanggal"],
            )
            if added:
                saved += 1

        time.sleep(REQUEST_DELAY_SECONDS)

    print(f"\nSelesai. {saved} baris baru disimpan ke {BPOM_OUTPUT_FILE}")


if __name__ == "__main__":
    run()
