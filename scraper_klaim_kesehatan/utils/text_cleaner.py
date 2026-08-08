"""
Fungsi pembersihan & preprocessing teks untuk Tahap B "Ekstraksi dan Normalisasi Klaim".

Mencakup pembersihan artefak scraping, penanganan URL/mention, normalisasi slang,
pengolahan partikel negasi, serta ekstraksi entitas kesehatan ringan.
"""

import re
from utils.slang_dictionary import get_slang_dict

# Partikel negasi penting dalam klaim kesehatan
NEGATION_WORDS = {"tidak", "bukan", "belum", "jangan", "tanpa", "tidak terbukti", "tidak ada", "bukanlah"}

# Kata kunci entitas medis dasar untuk penandaan ringan
MEDICAL_KEYWORDS = [
    "obat", "herbal", "vaksin", "diabetes", "kanker", "darah tinggi", "hipertensi",
    "kolesterol", "asam lambung", "ginjal", "jantung", "stroke", "paru", "hati",
    "virus", "bakteri", "infeksi", "suplemen", "vitamin", "detoks", "racun", "jamu"
]


def basic_clean(text: str) -> str:
    """Hilangkan whitespace berlebih & karakter non-printable."""
    if not text:
        return ""
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"[\x00-\x09\x0b\x0c\x0e-\x1f]", "", text)
    return text.strip()


def clean_social_text(text: str) -> str:
    """
    Pembersihan teks media sosial:
    - Menghapus URL (http/https), mention (@user), dan hashtag redundan (#tag)
    - Mempertahankan emoji & tanda baca (!, ?) untuk analisis emosi/sarkasme
    """
    if not text:
        return ""
    
    # Menghapus URL
    text = re.sub(r"https?://\S+|www\.\S+", "", text)
    # Menghapus mention
    text = re.sub(r"@\w+", "", text)
    # Menghapus simbol hashtag saja (mempertahankan kata hashtag-nya)
    text = re.sub(r"#(\w+)", r"\1", text)
    # Normalisasi spasi
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def normalize_slang(text: str) -> str:
    """Mengganti kata slang/tidak baku menggunakan kamus normalisasi slang."""
    if not text:
        return ""

    slang_dict = get_slang_dict()
    words = text.split()
    normalized = []
    
    for word in words:
        clean_word = word.lower().strip(".,!?:;\"'()[]{}")
        if clean_word in slang_dict:
            # Ganti kata slang dengan kata baku
            replaced = slang_dict[clean_word]
            normalized.append(replaced)
        else:
            normalized.append(word)
            
    return " ".join(normalized)


def process_negations(text: str) -> str:
    """
    Pengolahan negasi khusus:
    Mengisolasikan dan memberi penanda khusus pada kata negasi seperti 'tidak', 'bukan',
    'belum' agar polaritas klaim kesehatan tetap terjaga saat tokenisasi.
    """
    if not text:
        return ""

    words = text.split()
    processed = []
    
    for word in words:
        lower_word = word.lower()
        if lower_word in NEGATION_WORDS:
            processed.append(f"[NEG]_{lower_word}")
        else:
            processed.append(word)
            
    return " ".join(processed)


def extract_medical_entities_light(text: str) -> list:
    """
    Ekstraksi entitas kesehatan ringan:
    Menangkap nama penyakit, obat, suplemen, atau zat kesehatan dari teks.
    """
    if not text:
        return []

    text_lower = text.lower()
    found_entities = set()
    
    for keyword in MEDICAL_KEYWORDS:
        if keyword in text_lower:
            found_entities.add(keyword)
            
    return sorted(list(found_entities))


def looks_like_health_claim(text: str, min_words: int = 4) -> bool:
    """Filter sederhana untuk membuang teks yang terlalu pendek."""
    if not text:
        return False
    return len(text.split()) >= min_words
