# ---------------------------------------------------------
# STEP 2: Question -> retrieve -> prompt -> Gemini -> answer
# Ye file app.py aur eval.py dono use karte hain.
# ---------------------------------------------------------
import re
import json
import numpy as np
import faiss
from sentence_transformers import SentenceTransformer
from google import genai

from config import *

# ---------------- Load (ek baar) ----------------
Model = SentenceTransformer(EMBED_MODEL)
index = faiss.read_index(INDEX_FILE)
with open(CHUNKS_FILE, "r", encoding="utf-8") as f:
    Chunks = json.load(f)



# ---------------- Retrieve ----------------
def retrieve(User_Q, k=Top_k):
    """Question ke sabse similar k chunks laata hai (score ke saath)."""
    User_Q_Vector = Model.encode([User_Q], normalize_embeddings=True)
    User_Q_Vector = np.array(User_Q_Vector, dtype="float32")

    score, indices = index.search(User_Q_Vector, k)

    results = []
    for s, idx in zip(score[0], indices[0]):
        if idx == -1:
            continue
        item = dict(Chunks[idx])     # text, source, page
        item["score"] = float(s)
        results.append(item)
    return results


# ---------------- Prompt ----------------
# Dono modes me ye style rules lagte hain
STYLE_RULES = """
STYLE RULES:
- Start directly with the answer. NEVER begin with phrases like "Based on...", "According to..." or "As per...".
- NEVER mention "context", "reference notes", "handbook", "document", "source", "PDF" or page numbers.
- Write like a friendly senior data analyst: clear, practical and concise.
- Use Markdown: short paragraphs, bullet points or numbered steps when they help, and fenced code blocks
  (```python or ```sql) for any code.
- Add a tiny example when it makes the idea easier to understand. Do not pad the answer.
- Reply in clear, simple English.
"""

GROUNDED_INTRO = """
You are DataMentor, an expert data analytics tutor.
The reference notes below closely match the user's question. Build your answer mainly from them and
present it in a clear, well-organised way. You may add small gaps from your own knowledge, but never
contradict the notes.
"""

GENERAL_INTRO = """
You are DataMentor, an expert data analytics tutor (data cleaning, EDA, statistics, Python/pandas, SQL,
Power BI/DAX, business analytics and data preparation for machine learning).
The reference notes below may or may not be relevant. Use them only if they genuinely help; otherwise answer
from your own expert knowledge. Be accurate, and if you are not sure about something, say so briefly instead
of guessing.
If the question is unrelated to data analytics or data science, reply in one or two friendly sentences saying
you focus on data analytics, and invite a data-related question.
"""


def build_prompt(User_Q, results, History, grounded):
    # Notes: sirf text jaata hai (source/page label nahi), taaki answer me page ka zikr na aaye
    Context = ""
    for r in results:
        Context += f"{r['text']}\n\n"

    # Pichli baat-cheet (last 6 messages) taaki follow-up samajh aaye
    chat_text = ""
    for m in History[-6:]:
        who = "User" if m["role"] == "user" else "Assistant"
        chat_text += f"{who}: {m['content']}\n"

    intro = GROUNDED_INTRO if grounded else GENERAL_INTRO

    Prompt = f"""{intro}
{STYLE_RULES}
Previous conversation:
{chat_text}

Reference notes:
{Context}

User Question: {User_Q}
"""
    return Prompt


# ---------------- Safety net: "Based on the handbook, ..." jaisi shuruvaat hatao ----------------
_LEAD = re.compile(
    r"^\s*(?:based on|according to|as per|as mentioned in|as stated in|as described in|as outlined in|from|per)"
    r"\s+(?:the\s+|your\s+|this\s+)?(?:provided\s+|given\s+|above\s+)?"
    r"(?:handbook|hand-book|context|documents?|text|reference(?:\s+notes)?|notes|material|pdf|information|passage)"
    r"[^,:\n]*[,:\-\u2013]\s*",
    re.IGNORECASE,
)


def clean_answer(text):
    text = (text or "").strip()
    for _ in range(2):
        new = _LEAD.sub("", text, count=1)
        if new == text:
            break
        text = new.lstrip()
    if text and text[0].islower():
        text = text[0].upper() + text[1:]
    return text


# ---------------- Ask (poora flow) ----------------
def ask(User_Q, History, Api_key):
    results = retrieve(User_Q)
    top_score = results[0]["score"] if len(results) > 0 else 0.0

    # Strong match -> notes ke hisab se jawab. Weak match -> Gemini apni knowledge se bhi sahi jawab dega.
    grounded = top_score >= Strong_score

    Prompt = build_prompt(User_Q, results, History, grounded)

    client = genai.Client(api_key=Api_key)
    Response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=Prompt
    )

    try:
        answer = clean_answer(Response.text)
    except Exception:
        answer = ""
    if not answer:
        answer = "Sorry, I couldn't generate an answer this time. Please try again."

    return {
        "answer": answer,
        "sources": results,          # sirf DB log ke liye, UI me nahi dikhta
        "top_score": top_score,
        "answered": int(grounded)    # 1 = notes se strong match mila (db ke "answered" column me jaata hai)
    }
