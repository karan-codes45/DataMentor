# ---------------------------------------------------------
# STEP 4: Retrieval quality check
# Gemini ko call nahi karta, to free aur fast hai.
#
# Run:  python eval.py
# ---------------------------------------------------------
import json
from rag import retrieve
from eval_utils import evaluate, print_report
from config import Min_score

with open("eval_questions.json", "r", encoding="utf-8") as f:
    Questions = json.load(f)

res = evaluate(retrieve, Questions, Min_score)
print_report(res, Min_score)
