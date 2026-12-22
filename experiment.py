# ---------------------------------------------------------
# Chunk size / overlap AUR page-cleaning ka comparison ek saath.
# Tumhara saved index (vectorstore/) touch nahi hota, sab memory me hota hai.
# Output: terminal me table + results.md (README me paste kar do)
#
# Run:  python experiment.py
# ---------------------------------------------------------
import os
import json
import numpy as np
import faiss
from sentence_transformers import SentenceTransformer

from config import *
from eval_utils import evaluate
from prep import load_pages

# Jo (chunk_size, overlap) combinations compare karne hain
CONFIGS = [(500, 100), (1000, 200), (1500, 300)]

pdf_paths = [os.path.join(DATA_FOLDER, f) for f in sorted(os.listdir(DATA_FOLDER))
             if f.lower().endswith(".pdf")]


def read_pages(clean):
    out = []   # (source, page_no, text)
    for path in pdf_paths:
        for page_no, text in load_pages(path, clean=clean, verbose=False):
            out.append((os.path.basename(path), page_no, text))
    return out


with open("eval_questions.json", "r", encoding="utf-8") as f:
    Questions = json.load(f)

Model = SentenceTransformer(EMBED_MODEL)


def make_chunks(Pages, size, overlap):
    chunks = []
    step = size - overlap
    for source, page_no, text in Pages:
        for i in range(0, len(text), step):
            piece = text[i:i + size]
            if i > 0 and len(piece) <= overlap:
                continue
            if len(piece.strip()) < 50:
                continue
            chunks.append({"text": piece, "source": source, "page": page_no})
    return chunks


rows = []
for clean in [False, True]:
    Pages = read_pages(clean)
    label = "on" if clean else "off"
    for size, overlap in CONFIGS:
        chunks = make_chunks(Pages, size, overlap)
        Embedding = Model.encode([c["text"] for c in chunks], normalize_embeddings=True, show_progress_bar=False)
        Embedding = np.array(Embedding, dtype="float32")
        index = faiss.IndexFlatIP(Embedding.shape[1])
        index.add(Embedding)

        def search_fn(question, k, index=index, chunks=chunks):
            q = np.array(Model.encode([question], normalize_embeddings=True), dtype="float32")
            score, idx = index.search(q, k)
            return [dict(chunks[i], score=float(s)) for s, i in zip(score[0], idx[0]) if i != -1]

        res = evaluate(search_fn, Questions, Min_score)
        rows.append((label, size, overlap, len(chunks), res))
        print(f"cleaning {label} | chunk {size}/{overlap}: {len(chunks)} chunks | Hit@1 {res['hit1']:.0%} | "
              f"Hit@3 {res['hit3']:.0%} | Hit@5 {res['hit5']:.0%} | MRR {res['mrr']:.3f}")

# ---------------- Markdown table ----------------
lines = [
    "| Page cleaning | Chunk size | Overlap | Chunks | Hit@1 | Hit@3 | Hit@5 | MRR@5 | Unanswerable rejected |",
    "|---|---|---|---|---|---|---|---|---|",
]
for label, size, overlap, n, r in rows:
    rej = f"{r['reject_rate']:.0%}" if r["reject_rate"] is not None else "-"
    lines.append(f"| {label} | {size} | {overlap} | {n} | {r['hit1']:.0%} | {r['hit3']:.0%} | "
                 f"{r['hit5']:.0%} | {r['mrr']:.3f} | {rej} |")

table = "\n".join(lines)
print("\n" + table)
with open("results.md", "w", encoding="utf-8") as f:
    f.write(table + "\n")
print("\nSaved to results.md")
