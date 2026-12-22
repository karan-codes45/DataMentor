# ---------------------------------------------------------
# Evaluation ke helper functions (eval.py aur experiment.py dono use karte hain)
#
# Hit@k  : top-k chunks me se kisi ka page expected page se match hua?
# MRR@5  : sahi page kitne upar aaya (rank 1 -> 1.0, rank 2 -> 0.5, ...)
# Unanswerable questions: inka top score Min_score se NEECHE hona chahiye
#                         (tab bot "not found" bolega)
# ---------------------------------------------------------
import numpy as np


def evaluate(search_fn, Questions, min_score, k_max=5):
    """search_fn(question, k) -> list of dicts with 'page' and 'score'"""
    answerable = [q for q in Questions if q["type"] != "unanswerable"]
    unanswerable = [q for q in Questions if q["type"] == "unanswerable"]

    ranks = []          # sahi page ka rank (None = top-5 me nahi mila)
    ans_scores = []     # answerable questions ka top-1 score
    problems = []       # jo questions top-3 me miss hue

    for q in answerable:
        results = search_fn(q["question"], k_max)
        ans_scores.append(results[0]["score"] if results else 0.0)

        rank = None
        for i, r in enumerate(results, start=1):
            if r["page"] in q["pages"]:
                rank = i
                break
        ranks.append(rank)

        if rank is None or rank > 3:
            problems.append({
                "question": q["question"],
                "expected_pages": q["pages"],
                "got_pages": [r["page"] for r in results[:3]],
                "rank": rank,
            })

    def hit(k):
        return sum(1 for r in ranks if r is not None and r <= k) / len(answerable)

    mrr = sum(1 / r for r in ranks if r) / len(answerable)

    unans_scores = []
    for q in unanswerable:
        results = search_fn(q["question"], 1)
        unans_scores.append(results[0]["score"] if results else 0.0)

    return {
        "n_answerable": len(answerable),
        "n_unanswerable": len(unanswerable),
        "hit1": hit(1), "hit3": hit(3), "hit5": hit(5), "mrr": mrr,
        "pass_rate": sum(s >= min_score for s in ans_scores) / len(answerable),
        "reject_rate": (sum(s < min_score for s in unans_scores) / len(unans_scores)) if unans_scores else None,
        "ans_scores": ans_scores,
        "unans_scores": unans_scores,
        "problems": problems,
    }


def suggest_threshold(res):
    """Answerable ke low scores aur unanswerable ke high scores ke beech ka gap dhoondhta hai."""
    if not res["unans_scores"]:
        return None, "No unanswerable questions in the test set."
    lo = float(np.percentile(res["ans_scores"], 5))   # answerable me neeche ke 5% ka score
    hi = float(max(res["unans_scores"]))              # unanswerable ka sabse high score
    if hi < lo:
        return round((hi + lo) / 2, 2), f"Clean gap between {hi:.2f} and {lo:.2f}."
    return None, (f"Scores overlap (unanswerable max {hi:.2f} >= answerable 5th percentile {lo:.2f}). "
                  "Pick a value that rejects most unanswerable questions without dropping many answerable ones.")


def print_report(res, min_score):
    print(f"Answerable questions : {res['n_answerable']}")
    print(f"Unanswerable questions: {res['n_unanswerable']}\n")

    print("RETRIEVAL QUALITY (answerable questions)")
    print(f"  Hit@1 : {res['hit1']:.0%}")
    print(f"  Hit@3 : {res['hit3']:.0%}")
    print(f"  Hit@5 : {res['hit5']:.0%}")
    print(f"  MRR@5 : {res['mrr']:.3f}\n")

    print(f"THRESHOLD CHECK (Min_score = {min_score})")
    print(f"  Answerable questions that pass the threshold : {res['pass_rate']:.0%}  (higher is better)")
    if res["reject_rate"] is not None:
        print(f"  Unanswerable questions correctly rejected    : {res['reject_rate']:.0%}  (higher is better)")
    a = np.array(res["ans_scores"])
    print(f"  Answerable top-1 score : min {a.min():.2f} | median {np.median(a):.2f} | max {a.max():.2f}")
    if res["unans_scores"]:
        u = np.array(res["unans_scores"])
        print(f"  Unanswerable top-1 score: min {u.min():.2f} | median {np.median(u):.2f} | max {u.max():.2f}")
    if res["unans_scores"]:
        print("\n  Threshold sweep (kis value pe kitne sahi pass / reject hote hain):")
        print("    Min_score | answerable pass | unanswerable rejected")
        for t in [0.25, 0.30, 0.35, 0.40, 0.45]:
            ap = sum(s >= t for s in res["ans_scores"]) / len(res["ans_scores"])
            ur = sum(s < t for s in res["unans_scores"]) / len(res["unans_scores"])
            print(f"      {t:.2f}    |      {ap:4.0%}       |        {ur:4.0%}")
    value, msg = suggest_threshold(res)
    print("  " + msg)
    if value is not None:
        print(f"  Suggested Min_score ~ {value}")

    if res["problems"]:
        print(f"\nQUESTIONS THAT MISSED THE TOP-3 ({len(res['problems'])})")
        for p in res["problems"]:
            print(f"  - {p['question']}")
            print(f"      expected pages {p['expected_pages']} | got {p['got_pages']} | rank {p['rank']}")
