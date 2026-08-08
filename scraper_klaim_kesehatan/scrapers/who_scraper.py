"""
Scraper untuk publikasi berita, fact sheets, dan edukasi kesehatan WHO Indonesia.

Mengumpulkan informasi rujukan dan klarifikasi kesehatan resmi berbahasa Indonesia
dari World Health Organization (WHO) Indonesia.
"""

import re
import sys
import time
import os
import requests
from bs4 import BeautifulSoup

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import (
    WHO_BASE_URL,
    WHO_MAX_PAGES,
    WHO_OUTPUT_FILE,
    REQUEST_DELAY_SECONDS,
    DEFAULT_HEADERS,
)
from utils.dataset_writer import append_row
from utils.text_cleaner import basic_clean, looks_like_health_claim


def get_article_links(max_pages: int) -> list:
    """Mengumpulkan URL berita dan rilis edukasi kesehatan dari WHO Indonesia."""
    links = set()
    for page_num in range(1, max_pages + 1):
        url = f"{WHO_BASE_URL}/news?page={page_num}"
        print(f"[list] membuka {url}")
        try:
            resp = requests.get(url, headers=DEFAULT_HEADERS, timeout=20)
            if resp.status_code == 404:
                url = f"{WHO_BASE_URL}/news-room"
                resp = requests.get(url, headers=DEFAULT_HEADERS, timeout=20)
            resp.raise_for_status()
        except requests.RequestException as e:
            print(f"  gagal load listing WHO: {e}")
            break

        soup = BeautifulSoup(resp.text, "html.parser")
        page_links = set()
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if "/news/item/" in href or "/news-room/" in href or "/detail/" in href:
                full_url = href if href.startswith("http") else f"https://www.who.int{href}"
                page_links.add(full_url)

        if not page_links:
            print(f"[list] halaman {page_num} kosong, berhenti paginasi")
            break

        links.update(page_links)
        time.sleep(REQUEST_DELAY_SECONDS)

    return sorted(links)


def parse_article(url: str) -> dict:
    """Mengekstrak judul, konten edukasi/fakta kesehatan, dan tanggal dari WHO."""
    resp = requests.get(url, headers=DEFAULT_HEADERS, timeout=20)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    title_tag = soup.find("h1")
    title = basic_clean(title_tag.get_text()) if title_tag else ""

    paragraphs = soup.find_all("p")
    p_texts = [basic_clean(p.get_text()) for p in paragraphs if basic_clean(p.get_text())]
    body_text = " ".join(p_texts[:5])

    time_tag = soup.find(class_=re.compile(r"timestamp|date|time", re.I)) or soup.find("time")
    tanggal = basic_clean(time_tag.get_text()) if time_tag else ""

    return {
        "title": title,
        "content": body_text or title,
        "tanggal": tanggal,
    }


def run():
    print("=== Mengumpulkan Berita & Fact Sheet WHO Indonesia ===")
    links = get_article_links(WHO_MAX_PAGES)
    print(f"Ditemukan {len(links)} rujukan publikasi WHO Indonesia.")

    saved = 0
    for i, url in enumerate(links, 1):
        print(f"[{i}/{len(links)}] {url}")
        try:
            data = parse_article(url)
        except Exception as e:
            print(f"  gagal parse dokumen WHO: {e}")
            continue

        text_to_save = data["content"] if len(data["content"]) > len(data["title"]) else data["title"]

        if looks_like_health_claim(text_to_save):
            added = append_row(
                filepath=WHO_OUTPUT_FILE,
                sumber_platform="who",
                kanal="news_and_facts",
                teks_klaim_mentah=text_to_save,
                url_sumber=url,
                label_verifikasi="resmi_otoritas",  # Otoritas Internasional WHO
                tanggal=data["tanggal"],
            )
            if added:
                saved += 1

        time.sleep(REQUEST_DELAY_SECONDS)

    print(f"\nSelesai. {saved} baris baru disimpan ke {WHO_OUTPUT_FILE}")


if __name__ == "__main__":
    run()
