"""
Scraper komentar TikTok berdasarkan keyword pencarian, menggunakan
library unofficial TikTokApi (berbasis Playwright di belakang layar).

PENTING:
- TikTok memblokir request bot tanpa cookie session (`msToken`).
- Jika menjalankan via script ini, salin cookie `msToken` dari tiktok.com di browser:
  $env:TIKTOK_MS_TOKEN="isi_token_anda"; python main.py --source tiktok
- Sesuai Gambar 4.2 pada Proposal Gemastik, Anda juga dapat mengimpor file CSV hasil
  export extension Chrome 'TikTok Comment Export' langsung ke file data/tiktok_komentar_kesehatan.csv.
"""

import asyncio
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import (
    TIKTOK_KEYWORDS,
    TIKTOK_VIDEOS_PER_KEYWORD,
    TIKTOK_COMMENTS_PER_VIDEO,
    TIKTOK_OUTPUT_FILE,
)
from utils.dataset_writer import init_csv, append_row
from utils.text_cleaner import basic_clean, looks_like_health_claim


async def scrape_keyword(api, keyword: str) -> int:
    saved = 0
    print(f"\n=== Keyword: '{keyword}' ===")

    try:
        if hasattr(api.search, "videos"):
            videos_iter = api.search.videos(keyword, count=TIKTOK_VIDEOS_PER_KEYWORD)
        else:
            videos_iter = api.search.search_type(keyword, "item", count=TIKTOK_VIDEOS_PER_KEYWORD)
    except Exception as e:
        print(f"  gagal menginisialisasi pencarian TikTok: {e}")
        return saved

    try:
        async for video in videos_iter:
            video_id = getattr(video, "id", None)
            author = getattr(video, "author", None)
            username = getattr(author, "username", "user") if author else "user"
            
            if not video_id:
                continue

            video_url = f"https://www.tiktok.com/@{username}/video/{video_id}"
            print(f"  video: {video_url}")

            caption = basic_clean(getattr(video, "desc", "") or "")
            if looks_like_health_claim(caption):
                added = append_row(
                    filepath=TIKTOK_OUTPUT_FILE,
                    sumber_platform="tiktok_caption",
                    kanal=keyword,
                    teks_klaim_mentah=caption,
                    url_sumber=video_url,
                    label_verifikasi="belum_diverifikasi",
                )
                saved += int(added)

            try:
                comment_count = 0
                if hasattr(video, "comments"):
                    async for comment in video.comments(count=TIKTOK_COMMENTS_PER_VIDEO):
                        comment_text = basic_clean(getattr(comment, "text", "") or "")
                        if looks_like_health_claim(comment_text):
                            added = append_row(
                                filepath=TIKTOK_OUTPUT_FILE,
                                sumber_platform="tiktok_komentar",
                                kanal=keyword,
                                teks_klaim_mentah=comment_text,
                                url_sumber=video_url,
                                label_verifikasi="belum_diverifikasi",
                            )
                            saved += int(added)
                        comment_count += 1
            except Exception as e:
                print(f"    gagal ambil komentar: {e}")

    except Exception as e:
        print(f"  gagal mengambil video untuk keyword '{keyword}': {e}")

    return saved


async def run_async():
    # Inisialisasi header CSV TikTok
    init_csv(TIKTOK_OUTPUT_FILE)

    try:
        from TikTokApi import TikTokApi
    except ImportError:
        print("Pustaka TikTokApi belum terpasang. Jalankan: pip install TikTokApi")
        return

    try:
        async with TikTokApi() as api:
            ms_token = os.environ.get("TIKTOK_MS_TOKEN", None)
            print("Membuka sesi TikTok...")
            await api.create_sessions(
                ms_tokens=[ms_token] if ms_token else None,
                num_sessions=1,
                sleep_after=3,
                headless=True,
            )

            total_saved = 0
            for keyword in TIKTOK_KEYWORDS:
                total_saved += await scrape_keyword(api, keyword)

            print(f"\nSelesai. {total_saved} baris baru disimpan ke {TIKTOK_OUTPUT_FILE}")

    except Exception as e:
        print(f"\n[TikTok API Notice] Koneksi TikTok dideteksi bot oleh TikTok: {e}")
        print("\nUntuk mengisi file tiktok_komentar_kesehatan.csv, Anda dapat memilih salah satu cara:")
        print("Cara A (Otomatis via Script):")
        print("  1. Buka tiktok.com di Chrome (pastikan login)")
        print("  2. Buka DevTools (F12) -> Application -> Cookies -> tiktok.com")
        print("  3. Salin value cookie 'msToken'")
        print("  4. Jalankan: $env:TIKTOK_MS_TOKEN='isi_token_anda'; python main.py --source tiktok")
        print("Cara B (Sesuai Gambar 4.2 Proposal Gemastik):")
        print("  Gunakan Chrome Extension 'TikTok Comment Export' untuk mengunduh komentar TikTok, lalu simpan ke data/tiktok_komentar_kesehatan.csv")


def run():
    asyncio.run(run_async())


if __name__ == "__main__":
    run()
