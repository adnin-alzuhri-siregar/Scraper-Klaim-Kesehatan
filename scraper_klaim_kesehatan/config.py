"""
Konfigurasi umum untuk toolkit pengumpulan data klaim kesehatan.
Sesuaikan nilai-nilai di sini sebelum menjalankan scraper.
"""

import os

# ---------------------------------------------------------------------------
# Umum
# ---------------------------------------------------------------------------
OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "data")
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Jeda antar-request (detik) supaya tidak membebani server & lebih etis
REQUEST_DELAY_SECONDS = 2.0

# Header standar supaya request terlihat seperti browser wajar
DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "id-ID,id;q=0.9,en-US;q=0.8,en;q=0.7",
}

# ---------------------------------------------------------------------------
# TurnBackHoax (MAFINDO)
# ---------------------------------------------------------------------------
TURNBACKHOAX_BASE_URL = "https://turnbackhoax.id"
TURNBACKHOAX_CATEGORY = "Kesehatan"
TURNBACKHOAX_MAX_PAGES = 5          # jumlah halaman listing yang mau diambil
TURNBACKHOAX_OUTPUT_FILE = os.path.join(OUTPUT_DIR, "turnbackhoax_kesehatan.csv")

# ---------------------------------------------------------------------------
# Kemenkes RI (Portal Berita & Rilis Kemenkes)
# ---------------------------------------------------------------------------
KEMENKES_BASE_URL = "https://kemkes.go.id"
KEMENKES_CATEGORY = "rilis-media"
KEMENKES_MAX_PAGES = 5
KEMENKES_OUTPUT_FILE = os.path.join(OUTPUT_DIR, "kemenkes_kesehatan.csv")

# ---------------------------------------------------------------------------
# BPOM RI (Badan Pengawas Obat dan Makanan)
# ---------------------------------------------------------------------------
BPOM_BASE_URL = "https://www.pom.go.id"
BPOM_MAX_PAGES = 5
BPOM_OUTPUT_FILE = os.path.join(OUTPUT_DIR, "bpom_kesehatan.csv")

# ---------------------------------------------------------------------------
# WHO Indonesia (World Health Organization)
# ---------------------------------------------------------------------------
WHO_BASE_URL = "https://www.who.int/indonesia"
WHO_MAX_PAGES = 5
WHO_OUTPUT_FILE = os.path.join(OUTPUT_DIR, "who_kesehatan.csv")

# ---------------------------------------------------------------------------
# TikTok (unofficial, via TikTokApi + Playwright)
# ---------------------------------------------------------------------------
TIKTOK_KEYWORDS = [
    "obat herbal diabetes",
    "vaksin bahaya",
    "detoks racun tubuh",
    "obat kanker alami",
    "menurunkan darah tinggi cepat",
]
TIKTOK_VIDEOS_PER_KEYWORD = 15
TIKTOK_COMMENTS_PER_VIDEO = 30
TIKTOK_OUTPUT_FILE = os.path.join(OUTPUT_DIR, "tiktok_komentar_kesehatan.csv")

# Skema kolom output final (disamakan di semua sumber, mengacu ke desain
# "Ekstraksi Klaim Terstruktur" pada proposal: entitas, efek, kondisi, kutipan)
OUTPUT_COLUMNS = [
    "id",
    "sumber_platform",       # youtube / tiktok / turnbackhoax / kemenkes / bpom / who
    "kanal",                 # channel/kategori/tag asal
    "teks_klaim_mentah",     # teks asli (verbatim)
    "label_verifikasi",      # kalau ada dari fact-checker/otoritas: dibantah/resmi/terverifikasi, atau "belum_diverifikasi"
    "url_sumber",
    "tanggal",
    "waktu_scrape",
]
