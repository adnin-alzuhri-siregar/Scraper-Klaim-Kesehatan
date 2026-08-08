"""
Scraper untuk portal berita dan rilis resmi Kementerian Kesehatan RI (Kemenkes).

Menggunakan Playwright (Chromium) untuk mengambil rilis resmi, edukasi kesehatan,
dan imbauan resmi langsung dari portal Kementerian Kesehatan RI (kemkes.go.id).
"""

import re
import sys
import time
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import (
    KEMENKES_BASE_URL,
    KEMENKES_OUTPUT_FILE,
    REQUEST_DELAY_SECONDS,
)
from utils.dataset_writer import append_row
from utils.text_cleaner import basic_clean, looks_like_health_claim

EXCLUDE_SLUGS = [
    "/all", "/profil", "/layanan", "/kinerja", "/struktur", "#", "/resource",
    "/agenda", "/sitemap", "/tugas-dan-fungsi", "/visi-misi", "/filosofi-logo",
    "/home", "/category/", "/pengumuman", "/kalender"
]


def get_article_links_playwright(page) -> list:
    """Mengumpulkan URL artikel rilis media & berita dari portal Kemenkes dengan Playwright."""
    links = set()
    target_urls = [
        f"{KEMENKES_BASE_URL}/id/",
        f"{KEMENKES_BASE_URL}/id/rilis-media",
    ]

    for url in target_urls:
        print(f"[list] membuka {url}")
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=30000)
            page.wait_for_timeout(2500)

            hrefs = page.eval_on_selector_all(
                "a[href]",
                "elements => elements.map(el => el.href)",
            )
            for h in hrefs:
                if h.startswith("https://kemkes.go.id/id/") and len(h) > 28:
                    if not any(x in h for x in EXCLUDE_SLUGS):
                        links.add(h)

        except Exception as e:
            print(f"  gagal load listing Kemenkes ({url}): {e}")

        time.sleep(REQUEST_DELAY_SECONDS)

    return sorted(links)


def parse_article_playwright(page, url: str) -> dict:
    """Mengekstrak judul, konten ringkasan, dan tanggal artikel dari halaman Kemenkes."""
    page.goto(url, wait_until="domcontentloaded", timeout=30000)
    page.wait_for_timeout(1500)

    full_text = page.inner_text("body")
    lines = [line.strip() for line in full_text.split("\n") if line.strip()]

    h1_text = ""
    try:
        h1_text = page.inner_text("h1")
    except Exception:
        pass

    title = basic_clean(h1_text) if h1_text else (lines[0] if lines else "")
    body_text = basic_clean(" ".join(lines[1:10])) if len(lines) > 1 else title

    tanggal_match = re.search(r"\b(\d{1,2}\s+[A-Za-z]+\s+\d{4}|\d{2}/\d{2}/\d{4})\b", full_text)
    tanggal = tanggal_match.group(1) if tanggal_match else ""

    return {
        "title": title,
        "content": body_text or title,
        "tanggal": tanggal,
    }


def run():
    print("=== Mengumpulkan rilis resmi dan berita Kementerian Kesehatan RI (Kemenkes) ===")

    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
            )
            page = context.new_page()

            links = get_article_links_playwright(page)
            print(f"Ditemukan {len(links)} artikel rujukan Kemenkes.")

            saved = 0
            for i, url in enumerate(links, 1):
                print(f"[{i}/{len(links)}] {url}")
                try:
                    data = parse_article_playwright(page, url)
                except Exception as e:
                    print(f"  gagal parse artikel Kemenkes: {e}")
                    continue

                text_to_save = data["content"] if len(data["content"]) > len(data["title"]) else data["title"]

                if looks_like_health_claim(text_to_save):
                    added = append_row(
                        filepath=KEMENKES_OUTPUT_FILE,
                        sumber_platform="kemenkes",
                        kanal="rilis_media_dan_berita",
                        teks_klaim_mentah=text_to_save,
                        url_sumber=url,
                        label_verifikasi="resmi_otoritas",
                        tanggal=data["tanggal"],
                    )
                    if added:
                        saved += 1

                time.sleep(REQUEST_DELAY_SECONDS)

            browser.close()
            print(f"\nSelesai. {saved} baris baru disimpan ke {KEMENKES_OUTPUT_FILE}")

    except Exception as e:
        print(f"Gagal menjalankan Kemenkes scraper berbasis Playwright: {e}")


if __name__ == "__main__":
    run()
