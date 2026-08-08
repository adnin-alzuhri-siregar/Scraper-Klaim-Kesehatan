"""
Scraper untuk turnbackhoax.id kategori Kesehatan.

Menggunakan requests + BeautifulSoup untuk mengambil arsip klaim hoaks
dan narasi kutipan asli dari koalisi fact-checker MAFINDO.
"""

import re
import sys
import time
import os
import requests
import urllib3
from bs4 import BeautifulSoup

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import (
    TURNBACKHOAX_BASE_URL,
    TURNBACKHOAX_CATEGORY,
    TURNBACKHOAX_MAX_PAGES,
    TURNBACKHOAX_OUTPUT_FILE,
    REQUEST_DELAY_SECONDS,
    DEFAULT_HEADERS,
)
from utils.dataset_writer import append_row
from utils.text_cleaner import basic_clean, looks_like_health_claim


def get_article_links(category: str, max_pages: int) -> list:
    """Mengumpulkan URL artikel dari halaman listing turnbackhoax.id."""
    links = set()
    for page_num in range(1, max_pages + 1):
        url = f"{TURNBACKHOAX_BASE_URL}/articles?category={category}&page={page_num}"
        print(f"[list] membuka {url}")
        try:
            resp = requests.get(url, headers=DEFAULT_HEADERS, timeout=20, verify=False)
            resp.raise_for_status()
        except requests.RequestException as e:
            print(f"  gagal load listing TurnBackHoax: {e}")
            break

        soup = BeautifulSoup(resp.text, "html.parser")
        page_links = set()
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if "/articles/" in href or "/post/" in href or re.search(r"/\d+-", href):
                full_url = href if href.startswith("http") else f"{TURNBACKHOAX_BASE_URL}{href}"
                page_links.add(full_url)

        if not page_links:
            print(f"[list] halaman {page_num} kosong, berhenti paginasi")
            break

        links.update(page_links)
        time.sleep(REQUEST_DELAY_SECONDS)

    return sorted(links)


def parse_article(url: str) -> dict:
    """Mengambil judul, narasi (klaim asli), dan verdict dari artikel TurnBackHoax."""
    resp = requests.get(url, headers=DEFAULT_HEADERS, timeout=20, verify=False)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    full_text = soup.get_text()

    # Judul biasanya diawali label [SALAH], [MISLEADING], [HOAKS], dll
    title_tag = soup.find("h1") or soup.find("title")
    title_text = title_tag.get_text() if title_tag else full_text

    title_match = re.search(r"\[(SALAH|PENIPUAN|MISLEADING|HOAKS|KLARIFIKASI)\][^\n]*", title_text)
    title = title_match.group(0).strip() if title_match else basic_clean(title_text[:150])
    verdict_label = title_match.group(1).lower() if title_match else "dibantah"

    # Bagian "Narasi:" biasanya memuat kutipan asli klaim
    narasi_match = re.search(
        r"Narasi\s*:?\s*(.+?)(?:Penjelasan\s*:|Referensi\s*:|$)",
        full_text,
        re.DOTALL | re.IGNORECASE,
    )
    narasi = basic_clean(narasi_match.group(1)) if narasi_match else ""

    # Tanggal
    tanggal_match = re.search(r"\b(\d{2}/\d{2}/\d{4}|\d{1,2}\s+[A-Za-z]+\s+\d{4})\b", full_text)
    tanggal = tanggal_match.group(1) if tanggal_match else ""

    return {
        "title": basic_clean(title),
        "narasi": narasi,
        "verdict_label": verdict_label,
        "tanggal": tanggal,
    }


def run():
    print("=== Mengumpulkan daftar artikel TurnBackHoax kategori Kesehatan ===")
    links = get_article_links(TURNBACKHOAX_CATEGORY, TURNBACKHOAX_MAX_PAGES)
    print(f"Ditemukan {len(links)} artikel TurnBackHoax.")

    saved = 0
    for i, url in enumerate(links, 1):
        print(f"[{i}/{len(links)}] {url}")
        try:
            data = parse_article(url)
        except Exception as e:
            print(f"  gagal parse artikel TurnBackHoax: {e}")
            continue

        text_to_save = data["narasi"] or data["title"]

        if looks_like_health_claim(text_to_save):
            added = append_row(
                filepath=TURNBACKHOAX_OUTPUT_FILE,
                sumber_platform="turnbackhoax",
                kanal=TURNBACKHOAX_CATEGORY,
                teks_klaim_mentah=text_to_save,
                url_sumber=url,
                label_verifikasi=data["verdict_label"],
                tanggal=data["tanggal"],
            )
            if added:
                saved += 1

        time.sleep(REQUEST_DELAY_SECONDS)

    print(f"\nSelesai. {saved} baris baru disimpan ke {TURNBACKHOAX_OUTPUT_FILE}")


if __name__ == "__main__":
    run()
