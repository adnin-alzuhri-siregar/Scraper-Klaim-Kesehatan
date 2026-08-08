"""
CLI terpusat untuk menjalankan scraper pengumpulan data klaim kesehatan.

Contoh pemakaian:
    python main.py --source turnbackhoax
    python main.py --source tiktok
    python main.py --source kemenkes
    python main.py --source bpom
    python main.py --source who
    python main.py --source all
"""

import argparse


def main():
    parser = argparse.ArgumentParser(
        description="Toolkit Scraper Data Klaim & Korpus Otoritatif Kesehatan Berbahasa Indonesia"
    )
    parser.add_argument(
        "--source",
        choices=["turnbackhoax", "tiktok", "kemenkes", "bpom", "who", "all"],
        required=True,
        help="Sumber data yang ingin di-scrape",
    )
    args = parser.parse_args()

    if args.source in ("turnbackhoax", "all"):
        from scrapers import turnbackhoax_scraper
        turnbackhoax_scraper.run()

    if args.source in ("tiktok", "all"):
        from scrapers import tiktok_scraper
        tiktok_scraper.run()

    if args.source in ("kemenkes", "all"):
        from scrapers import kemenkes_scraper
        kemenkes_scraper.run()

    if args.source in ("bpom", "all"):
        from scrapers import bpom_scraper
        bpom_scraper.run()

    if args.source in ("who", "all"):
        from scrapers import who_scraper
        who_scraper.run()


if __name__ == "__main__":
    main()

