# 📊 DataMentor: Data Analytics Assistant

A chat assistant that answers data analytics questions (data cleaning, EDA, statistics, pandas, SQL, Power BI/DAX)
using **Retrieval-Augmented Generation (RAG)** over a data analysis handbook. When the handbook matches the question
well, the answer is built from it; when the match is weak, the model answers from its own knowledge instead.

### 🔗 [Live demo: datamentor45.streamlit.app](https://datamentor45.streamlit.app/)

> The app sleeps after a period of inactivity. If you see a "wake up" page, click the button and wait a few seconds.
> Guests can ask 5 questions per session; logged-in users can ask 30.

<p align="center">
  <img src="docs/screenshots/01-home.png" alt="DataMentor home screen" width="800">
</p>

## Screenshots

| Chat with a code answer | Sidebar and quick topics |
|---|---|
| <img src="docs/screenshots/02-chat.png" alt="Chat answer with code" width="420"> | <img src="docs/screenshots/03-sidebar.png" alt="Sidebar with quick topics" width="420"> |

## How it works
```
PDF -> clean pages -> chunks (1000 chars, 200 overlap) -> MiniLM embeddings -> FAISS index (saved to disk)

Question -> embedding -> top-3 chunks -> similarity >= 0.40 ?
              yes: answer mainly from the retrieved notes
              no : answer from the model's own knowledge (off-topic questions are politely declined)
          -> Gemini -> answer -> SQLite log + 👍/👎 feedback
```

## Key features
- **Page cleaning before indexing**: removes the cover, contents pages and repeated headers/footers
- **Cosine-similarity retrieval**: normalised MiniLM embeddings with a FAISS inner-product index
- **Two answer modes** chosen by the retrieval score (grounded in the notes vs. general knowledge)
- **Multi-turn chat** with quick topics, chat export and 👍/👎 feedback logging
- **Reliable under load**: automatic retries and backup models when the Gemini API is busy, with friendly error messages
- **Evaluation harness**: Hit@k, MRR, threshold analysis and a chunk-size experiment script

## Evaluation
Retrieval was evaluated on 36 questions: 30 answerable (each with its expected source page, keyword-verified
against the page text) and 6 unanswerable. A hit means a retrieved chunk came from an expected page.

| Page cleaning | Chunk size | Overlap | Chunks | Hit@1 | Hit@3 | Hit@5 | MRR@5 |
|---|---|---|---|---|---|---|---|
| off | 500 | 100 | 260 | 63% | 83% | 90% | 0.732 |
| off | 1000 | 200 | 136 | 60% | 83% | 90% | 0.715 |
| off | 1500 | 300 | 97 | 67% | 77% | 93% | 0.755 |
| on | 500 | 100 | 184 | 80% | 90% | 97% | 0.861 |
| **on** | **1000** | **200** | **99** | **80%** | **93%** | **93%** | **0.856** |
| on | 1500 | 300 | 70 | 83% | 90% | 93% | 0.869 |

**Findings**
- Removing contents pages and repeated headers raised Hit@3 from 83% to 93% and MRR@5 from 0.715 to 0.856
  (chunk size 1000/200). Contents pages were the main source of false matches.
- Chunk size (500 to 1500) made no meaningful difference: with 30 questions, one question is 3.3 points.
- Top-1 similarity for answerable questions had a median of 0.49 (range 0.30 to 0.64), while off-topic questions
  stayed below 0.33. The "strong match" threshold was set to 0.40 from this.

**Limitations**
- Small test set (30 answerable questions); results are indicative, not statistically tight.
- Questions were written from the handbook's own headings, so they are likely easier than real user questions.
- The evaluation measures retrieval only, not the correctness of generated answers.
- Chat logs use SQLite, which is not persistent on free hosting.

## Run locally
```bash
pip install -r requirements.txt
# put your PDF in data/, then build the index (a pre-built index is already in vectorstore/)
python ingest.py
# add these to a .env file (or Streamlit Cloud secrets):
#   GEMINI_API_KEY=your_key
#   APP_USERNAME=choose_a_username
#   APP_PASSWORD=choose_a_strong_password
python -m streamlit run app.py
```
Evaluation: `python eval.py` (current index) and `python experiment.py` (chunk size and cleaning comparison).

## Project structure
| File | Purpose |
|---|---|
| `app.py` | Streamlit chat UI |
| `auth.py` | login screen (one shared username and password, or continue as guest) |
| `rag.py` | retrieval, prompt modes, Gemini calls with retry and fallback |
| `ingest.py` / `prep.py` | PDF cleaning, chunking, embedding, FAISS index |
| `config.py` | chunk size, overlap, top-k, thresholds, model names |
| `db.py` | SQLite chat logs and feedback |
| `eval.py` / `eval_utils.py` / `experiment.py` | retrieval evaluation and experiments |
| `eval_questions.json` | 36-question test set |
| `docs/screenshots/` | README images |

## Tech stack
Python, Streamlit, FAISS, sentence-transformers (all-MiniLM-L6-v2), Google Gemini API, SQLite, pypdf

## Author
**Karan Pawar** · [GitHub](https://github.com/karan-codes45) · [LinkedIn](https://www.linkedin.com/in/karan-pawar-9a645a2ab)