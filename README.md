<div align="center">

# 📊 DataMentor

**An AI assistant for data analytics questions, built with Retrieval-Augmented Generation (RAG).**

[![Live Demo](https://img.shields.io/badge/Live%20Demo-datamentor45.streamlit.app-FF4B4B?logo=streamlit&logoColor=white)](https://datamentor45.streamlit.app/)
![Retrieval Hit@3](https://img.shields.io/badge/Retrieval%20Hit%403-93%25-brightgreen)
![MRR@5](https://img.shields.io/badge/MRR%405-0.86-brightgreen)
![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![FAISS](https://img.shields.io/badge/FAISS-vector%20search-8b5cf6)
![Gemini](https://img.shields.io/badge/Google-Gemini%20API-4285F4?logo=google&logoColor=white)

<img src="docs/screenshots/01-home.png" alt="DataMentor home screen" width="860">

</div>

## Overview
DataMentor answers practical data analytics questions: data cleaning, EDA, statistics, pandas, SQL and Power BI/DAX.
It searches a data analysis handbook for the passages that best match the question. When the match is strong, the
answer is built from those passages. When the match is weak, the model answers from its own knowledge instead, and
politely declines questions that are unrelated to data analytics.

**Try it:** [datamentor45.streamlit.app](https://datamentor45.streamlit.app/)
> The app sleeps after a period of inactivity. If you see a "wake up" page, click the button and wait a few seconds.
> The demo allows 30 questions per session.

## Screenshots
<div align="center">

<img src="docs/screenshots/02-chat.png" alt="A chat answer about why SQL is used in data analysis" width="860">

<br><br>

<img src="docs/screenshots/03-sidebar.png" alt="Sidebar with new chat, quick topics, chat history and usage" width="520">

</div>

## Features
- **Smart answer modes:** the retrieval score decides whether to ground the answer in the retrieved notes or let the model use its own knowledge
- **Cleaner index:** cover pages, contents pages and repeated headers/footers are removed before indexing
- **Semantic search:** MiniLM embeddings with a FAISS cosine-similarity index
- **Multi-turn chat:** follow-up questions work, with quick topics, chat history, export and 👍/👎 feedback
- **Reliable under load:** automatic retries and backup models when the Gemini API is busy, with friendly error messages and a retry button
- **Measured quality:** an evaluation harness (Hit@k, MRR, threshold analysis) and a chunk-size experiment script
- **Demo safeguards:** per-session question limit and API key kept in secrets

## How it works
```mermaid
flowchart LR
    subgraph Indexing["Indexing (run once)"]
        A["PDF"] --> B["Clean pages<br/>skip cover and contents,<br/>strip headers"]
        B --> C["Chunk<br/>1000 chars, 200 overlap"]
        C --> D["MiniLM embeddings"]
        D --> E[("FAISS index")]
    end
    subgraph Chat["Chat (every question)"]
        Q["User question"] --> R["Embed and retrieve top 3"]
        E -.-> R
        R --> S{"Top similarity<br/>at least 0.40?"}
        S -- "Yes" --> G1["Answer mainly from<br/>retrieved notes"]
        S -- "No" --> G2["Answer from model knowledge<br/>(off-topic is declined)"]
        G1 --> L["Gemini<br/>retry and backup models"]
        G2 --> L
        L --> ANS["Answer and feedback logging"]
    end
```

## Evaluation
Retrieval was evaluated on 36 questions: 30 answerable (each with its expected source page, keyword-verified against
the page text) and 6 unanswerable. A hit means a retrieved chunk came from an expected page.

<div align="center">
<img src="docs/eval-results.png" alt="Hit@k before and after page cleaning" width="720">
</div>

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

## Engineering decisions
| Decision | Why |
|---|---|
| Clean pages before chunking | Error analysis showed contents and cover pages were outranking real content; removing them gave the biggest gain |
| Two answer modes instead of a hard "not found" | Similarity scores are low even for good matches (median 0.49), so a strict cut-off rejected valid questions. A softer threshold lets the model help when notes are weak |
| Prompt keeps source labels out of the context | Prevents answers that say "according to page 8"; answers read naturally |
| Retry, backup models and friendly errors | The Gemini API can return 503 under load; users should see a retry button, not a raw error |
| Per-session question limit | Protects the free API quota on a public demo |
| Evaluation before tuning | Chunk size and thresholds were chosen from measured results, not guesses |

## Limitations and next steps
- The test set is small (30 answerable questions), so results are indicative rather than statistically tight.
- Questions were written from the handbook's own headings, so they are likely easier than real user questions. A held-out set written in users' own words is the next step.
- The evaluation measures retrieval only, not the correctness of generated answers.
- Chat logs use SQLite, which is not persistent on free hosting.
- Planned: hybrid search (BM25 + embeddings) for exact-term queries, and answer-quality evaluation.

## Run locally
```bash
git clone https://github.com/karan-codes45/DataMentor.git
cd DataMentor
pip install -r requirements.txt

# add your key to a .env file
echo GEMINI_API_KEY=your_key > .env

# a pre-built index is already in vectorstore/. To rebuild it from your own PDF:
#   put the PDF in data/ and run: python ingest.py

python -m streamlit run app.py
```
Evaluation: `python eval.py` (current index) and `python experiment.py` (chunk size and page-cleaning comparison).

## Project structure
| File | Purpose |
|---|---|
| `app.py` | Streamlit chat UI |
| `rag.py` | retrieval, prompt modes, Gemini calls with retry and fallback |
| `ingest.py` / `prep.py` | PDF cleaning, chunking, embedding, FAISS index |
| `config.py` | chunk size, overlap, top-k, thresholds, model names |
| `db.py` | SQLite chat logs and feedback |
| `eval.py` / `eval_utils.py` / `experiment.py` | retrieval evaluation and experiments |
| `eval_questions.json` | 36-question test set |
| `docs/` | README images |

## Tech stack
Python · Streamlit · FAISS · sentence-transformers (all-MiniLM-L6-v2) · Google Gemini API · SQLite · pypdf

## Author
**Karan Pawar** · [GitHub](https://github.com/karan-codes45) · [LinkedIn](https://www.linkedin.com/in/karan-pawar-9a645a2ab)
