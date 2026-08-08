# Toolkit Pengumpulan Data — Klasifikasi Risiko & Kontekstualisasi Klaim Kesehatan Berbahasa Indonesia (LLM-RAG)

Toolkit ini mengumpulkan data mentah untuk dua kanal sesuai dengan batasan penelitian pada proposal:

- **Kanal 2 (Klaim Terverifikasi & Korpus Otoritatif)**:
  - `turnbackhoax_scraper.py` — mengambil klaim hoaks kesehatan yang sudah dibantah oleh koalisi *fact-checker* MAFINDO (beserta narasi kutipan aslinya).
  - `kemenkes_scraper.py` — mengambil rilis resmi, edukasi, dan klarifikasi hoaks dari **Kementerian Kesehatan RI**.
  - `bpom_scraper.py` — mengambil Penjelasan Publik & dokumentasi klarifikasi obat/makanan dari **BPOM RI**.
  - `who_scraper.py` — mengambil berita, *fact sheets*, dan lembar mitos vs fakta dari **WHO Indonesia**.
- **Kanal 1 (Klaim Organik / Unverified)**:
  - `tiktok_scraper.py` — mengambil caption dan komentar video TikTok berdasarkan kata kunci klaim kesehatan.

Data YouTube (via YouTube Data API v3) dikumpulkan melalui API resmi tersendiri — tinggal gabungkan file CSV YouTube Anda dengan skema kolom yang sama seperti di `config.py` (`OUTPUT_COLUMNS`) supaya semua sumber data konsisten.

## 1. Instalasi

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

pip install -r requirements.txt
python -m playwright install chromium
```

## 2. Menjalankan scraper

```bash
# Scrape satu sumber spesifik
python main.py --source turnbackhoax
python main.py --source tiktok
python main.py --source kemenkes
python main.py --source bpom
python main.py --source who

# Scrape semuanya sekaligus
python main.py --source all
```

Hasilnya tersimpan di folder `data/` dalam format CSV, dengan kolom yang sama di semua sumber (lihat `OUTPUT_COLUMNS` di `config.py`):

| Kolom | Keterangan |
|---|---|
| `id` | ID unik acak per baris (UUID 8 karakter) |
| `sumber_platform` | asal data (`turnbackhoax` / `kemenkes` / `bpom` / `who` / `tiktok_caption` / `tiktok_komentar`) |
| `kanal` | kategori/keyword/tag yang dipakai saat scraping |
| `teks_klaim_mentah` | teks asli, belum dinormalisasi |
| `label_verifikasi` | status dari fact-checker/otoritas (`dibantah`, `resmi_otoritas`, atau `belum_diverifikasi`) |
| `url_sumber` | tautan sumber (dipakai juga untuk cegah duplikat) |
| `tanggal` | tanggal publikasi (kalau berhasil terbaca) |
| `waktu_scrape` | timestamp saat data diambil |

Scraper otomatis melewati baris yang `url_sumber`-nya sudah ada di file CSV, jadi aman dijalankan berkali-kali (resume) tanpa duplikasi.

## 3. Catatan khusus TikTok

TikTok Research API resmi **tidak bisa diajukan dari Indonesia**, jadi scraper ini pakai library unofficial `TikTokApi`. Beberapa hal penting:

- Kadang perlu `ms_token` supaya lebih stabil. Cara ambil manual:
  1. Login ke tiktok.com di Chrome
  2. Buka DevTools (F12) → tab **Application** → **Cookies** → `tiktok.com`
  3. Salin value cookie bernama `msToken`
  4. Jalankan scraper dengan: `TIKTOK_MS_TOKEN="isi_token_disini" python main.py --source tiktok`
- Kalau scraper tiba-tiba error/kosong, kemungkinan besar TikTok mengubah struktur situsnya — cek update terbaru di [github.com/davidteather/TikTok-Api](https://github.com/davidteather/TikTok-Api)
- Jangan scraping dalam volume besar dalam waktu singkat, supaya tidak kena rate-limit/blokir sementara.

## 4. Catatan khusus turnbackhoax.id & Portal Resmi

- `turnbackhoax.id` me-render konten pakai JavaScript, jadi scraper memakai Playwright (*browser automation*).
- Situs resmi Kemenkes RI, BPOM RI, dan WHO Indonesia me-render HTML dari server side, sehingga scraper memakai `requests` + `BeautifulSoup`.

## 5. Etika & batasan penggunaan

- Semua scraper di sini hanya mengambil **konten publik** (bukan grup privat, bukan chat pribadi, bukan akun yang di-lock).
- Sesuaikan `REQUEST_DELAY_SECONDS` di `config.py` (default 2 detik) — jangan diturunkan terlalu rendah supaya tidak membebani server target.
- Untuk data pesan berantai WhatsApp, scraper ini mengambilnya via kutipan narasi asli yang telah dipublikasikan dan diarsipkan di turnbackhoax.id dan portal klarifikasi resmi.

## 6. Langkah selanjutnya setelah data terkumpul

Setelah semua CSV terkumpul (YouTube + TurnBackHoax + Kemenkes + BPOM + WHO + TikTok), gabungkan jadi satu file, lalu lanjut ke **Tahap B: Ekstraksi dan Normalisasi Klaim** pada pipeline (cleaning, normalisasi slang, tokenisasi WordPiece IndoBERT, penanganan negasi, penandaan entitas medis) sebelum masuk ke proses labeling dan Retrieval-Augmented Generation (RAG).

