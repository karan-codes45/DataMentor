# ---------------------------------------------------------
# STEP 1: PDF -> (safai) -> Chunks -> Embedding -> FAISS index -> disk pe save
# Ye script ek baar chalao (ya jab PDF change ho).
#
# Run:  python ingest.py
# ---------------------------------------------------------
import os
import json
import numpy as np
import faiss
from sentence_transformers import SentenceTransformer

from config import *
from prep import load_pages     # NAYA: cover, contents aur header/footer hataata hai

os.makedirs(STORE_FOLDER, exist_ok=True)

pdf_files = [f for f in os.listdir(DATA_FOLDER) if f.lower().endswith(".pdf")]
if len(pdf_files) == 0:
    print("data/ folder me koi PDF nahi mila. Pehle PDF daalo.")
    raise SystemExit

# ---------------- Chunking ----------------
Chunks = []   # har item ek dict: {"text": ..., "source": ..., "page": ...}

for pdf_name in pdf_files:
    Pages = load_pages(os.path.join(DATA_FOLDER, pdf_name))   # [(page_no, text), ...] saaf kiye hue
    print(pdf_name, "->", len(Pages), "pages used")

    for page_no, text in Pages:
        step = Chunk_size - Overlap          # har baar 800 aage badhenge, 200 peeche ka repeat
        for i in range(0, len(text), step):
            piece = text[i:i + Chunk_size]

            if i > 0 and len(piece) <= Overlap:   # last chhota piece pehle chunk me already hai
                continue
            if len(piece.strip()) < 50:           # bahut chhota/khali chunk bekaar hai
                continue

            Chunks.append({
                "text": piece,
                "source": pdf_name,
                "page": page_no
            })

print("Total chunks:", len(Chunks))

# ---------------- Embedding ----------------
Model = SentenceTransformer(EMBED_MODEL)
texts = [c["text"] for c in Chunks]

Embedding = Model.encode(texts, normalize_embeddings=True, show_progress_bar=True)
Embedding = np.array(Embedding, dtype="float32")
print("Embedding shape:", Embedding.shape)

# ---------------- FAISS index ----------------
demn = Embedding.shape[1]
index = faiss.IndexFlatIP(demn)
index.add(Embedding)

# ---------------- Disk pe save ----------------
faiss.write_index(index, INDEX_FILE)
with open(CHUNKS_FILE, "w", encoding="utf-8") as f:
    json.dump(Chunks, f, ensure_ascii=False)

print("Done! Index saved:", INDEX_FILE)
