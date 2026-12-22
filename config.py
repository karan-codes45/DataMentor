# ---------------------------------------------------------
# Saari settings ek hi jagah. Kuch badalna ho to yahin badlo.
# ---------------------------------------------------------
import os

DATA_FOLDER = "data"                      # yahan apne PDFs daalo
STORE_FOLDER = "vectorstore"              # ingest.py yahan index save karega
INDEX_FILE = os.path.join(STORE_FOLDER, "faiss.index")
CHUNKS_FILE = os.path.join(STORE_FOLDER, "chunks.json")
DB_FILE = "chat_logs.db"                  # SQLite file (chat logging ke liye)

Chunk_size = 1000      # tumhare notebook me bhi 1000 tha
Overlap = 200          # NAYA: do chunks ke beech 200 chars common, taaki baat beech me na kate
Top_k = 3              # kitne chunks retrieve karne hain
Min_score = 0.30       # sirf eval.py ke threshold-check me use hota hai
Strong_score = 0.40    # NAYA: top match isse upar ho to jawab notes ke hisab se; neeche ho to Gemini apni knowledge se bhi jawab dega

EMBED_MODEL = "sentence-transformers/all-MiniLM-L6-v2"   # same model jo tumne use kiya
GEMINI_MODEL = "gemini-3.8-flash"                        # same model name jo tumhare notebook me hai
GEMINI_FALLBACK_MODELS = ["gemini-3.5-flash-lite", "gemini-flash-latest"]   # primary model busy ho to ye try honge
