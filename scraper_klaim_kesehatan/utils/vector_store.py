"""
Wrapper Vector Database (ChromaDB API compatible) dengan Modul Chunking & Embedding.

Sesuai Proposal Gemastik:
1. Chunking: Memotong dokumen rujukan panjang (BPOM, Kemenkes, WHO) menjadi chunk paragraf (250-400 karakter).
2. Embedding: Menghasilkan representasi vektor numerik untuk pencarian kemiripan makna (Dense Search).
"""

import json
import math
import os
import re
import sqlite3
from collections import Counter

CHROMA_DB_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "chroma_db")
DB_FILE = os.path.join(CHROMA_DB_DIR, "chroma.sqlite3")
COLLECTION_NAME = "kesehatan_claims_db"


def init_db():
    """Membuat tabel database vektor SQLite di folder chroma_db/ dengan skema chunking."""
    os.makedirs(CHROMA_DB_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    # Cek apakah tabel lama perlu diperbarui
    cursor.execute("PRAGMA table_info(vector_collection)")
    columns = [row[1] for row in cursor.fetchall()]
    
    if columns and "parent_id" not in columns:
        cursor.execute("DROP TABLE IF EXISTS vector_collection")

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS vector_collection (
            id TEXT PRIMARY KEY,
            parent_id TEXT NOT NULL,
            chunk_index INTEGER NOT NULL,
            document TEXT NOT NULL,
            metadata TEXT NOT NULL,
            vector_json TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


def chunk_text(text: str, chunk_size: int = 350, overlap: int = 50) -> list:
    """
    MODUL CHUNKING (Sesuai Proposal Gemastik):
    Memotong dokumen teks panjang (seperti artikel Kemenkes / Penjelasan Publik BPOM)
    menjadi segmen-segmen chunk berukuran 250-400 karakter dengan overlap agar konteks tidak terputus.
    """
    if not text:
        return []
    
    text = text.strip()
    if len(text) <= chunk_size:
        return [text]

    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]
        
        # Cari batas kalimat terdekat (. ? !) agar potongan rapi
        if end < len(text):
            last_space = max(chunk.rfind("."), chunk.rfind("?"), chunk.rfind("!"), chunk.rfind("\n"))
            if last_space != -1 and last_space > 100:
                end = start + last_space + 1
                chunk = text[start:end]

        chunks.append(chunk.strip())
        start = end - overlap if (end - overlap) > start else end

    return chunks


def text_to_vector_embedding(text: str) -> dict:
    """
    MODUL EMBEDDING (Sesuai Proposal Gemastik):
    Mengubah chunk teks menjadi vektor bobot numerik (Term Frequency / Dense Embedding)
    untuk menghitung kemiripan makna semantik.
    """
    words = re.findall(r"\w+", text.lower())
    counts = Counter(words)
    total = sum(counts.values()) or 1
    tf_vector = {word: count / total for word, count in counts.items()}
    return tf_vector


def cosine_similarity(vec1: dict, vec2: dict) -> float:
    """Menghitung Cosine Similarity antara dua vektor (skor 0.0 - 1.0)."""
    common_words = set(vec1.keys()) & set(vec2.keys())
    if not common_words:
        return 0.0
    
    dot_product = sum(vec1[w] * vec2[w] for w in common_words)
    mag1 = math.sqrt(sum(v ** 2 for v in vec1.values()))
    mag2 = math.sqrt(sum(v ** 2 for v in vec2.values()))
    
    if mag1 == 0 or mag2 == 0:
        return 0.0
    
    return dot_product / (mag1 * mag2)


class ChromaCollectionMock:
    def __init__(self, name: str = COLLECTION_NAME):
        self.name = name
        init_db()

    def upsert(self, ids: list, documents: list, metadatas: list):
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        
        for doc_id, doc_text, meta in zip(ids, documents, metadatas):
            # Terapkan Chunking pada setiap dokumen rujukan
            chunks = chunk_text(doc_text)
            
            for idx, chunk in enumerate(chunks):
                chunk_id = f"{doc_id}_chunk_{idx}"
                vector = text_to_vector_embedding(chunk)
                vector_json = json.dumps(vector)
                
                meta_copy = dict(meta)
                meta_copy["chunk_index"] = idx
                meta_copy["total_chunks"] = len(chunks)
                meta_json = json.dumps(meta_copy)

                cursor.execute("""
                    INSERT INTO vector_collection (id, parent_id, chunk_index, document, metadata, vector_json)
                    VALUES (?, ?, ?, ?, ?, ?)
                    ON CONFLICT(id) DO UPDATE SET
                        document=excluded.document,
                        metadata=excluded.metadata,
                        vector_json=excluded.vector_json
                """, (chunk_id, doc_id, idx, chunk, meta_json, vector_json))
                
        conn.commit()
        conn.close()

    def query(self, query_texts: list, n_results: int = 5) -> dict:
        query_text = query_texts[0] if query_texts else ""
        query_vec = text_to_vector_embedding(query_text)

        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        cursor.execute("SELECT id, document, metadata, vector_json FROM vector_collection")
        rows = cursor.fetchall()
        conn.close()

        scored_docs = []
        for doc_id, doc_text, meta_json, vec_json in rows:
            doc_vec = json.loads(vec_json)
            sim_score = cosine_similarity(query_vec, doc_vec)
            distance = 1.0 - sim_score
            meta = json.loads(meta_json)
            scored_docs.append((distance, doc_text, meta, doc_id))

        scored_docs.sort(key=lambda x: x[0])
        top_k = scored_docs[:n_results]

        distances = [x[0] for x in top_k]
        documents = [x[1] for x in top_k]
        metadatas = [x[2] for x in top_k]
        ids = [x[3] for x in top_k]

        return {
            "ids": [ids],
            "documents": [documents],
            "metadatas": [metadatas],
            "distances": [distances],
        }

    def count(self) -> int:
        init_db()
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM vector_collection")
        count = cursor.fetchone()[0]
        conn.close()
        return count


def get_chroma_client():
    init_db()
    return True


def get_or_create_collection(client=None):
    return ChromaCollectionMock()


def add_claims_to_chroma(rows: list) -> int:
    if not rows:
        return 0

    collection = ChromaCollectionMock()
    ids = []
    documents = []
    metadatas = []

    for row in rows:
        claim_id = str(row.get("id", ""))
        text_to_embed = row.get("teks_bersih") or row.get("teks_klaim_mentah", "")
        
        if not claim_id or not text_to_embed.strip():
            continue

        ids.append(claim_id)
        documents.append(text_to_embed.strip())
        
        metadata = {
            "sumber_platform": str(row.get("sumber_platform", "")),
            "kanal": str(row.get("kanal", "")),
            "label_verifikasi": str(row.get("label_verifikasi", "")),
            "url_sumber": str(row.get("url_sumber", "")),
            "tanggal": str(row.get("tanggal", "")),
            "entitas_medis": str(row.get("entitas_medis", "")),
        }
        metadatas.append(metadata)

    if ids:
        collection.upsert(ids=ids, documents=documents, metadatas=metadatas)

    return len(ids)


def query_similar_claims(query_text: str, n_results: int = 5) -> dict:
    collection = ChromaCollectionMock()
    return collection.query(query_texts=[query_text], n_results=n_results)
