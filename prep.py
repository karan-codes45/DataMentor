# ---------------------------------------------------------
# PDF pages ko index karne se PEHLE saaf karta hai (ingest.py aur experiment.py dono use karte hain)
#
# 3 cheezein hataata hai jo retrieval ko bekaar matches dete hain:
#   1. Cover page            (Skip_pages)
#   2. Contents / TOC pages  (dotted lines ". . . . 12" se auto-detect)
#   3. Repeated header/footer (jo line aadhe se zyada pages pe repeat ho, jaise "... Page 12")
# ---------------------------------------------------------
import re
from pypdf import PdfReader

Skip_pages = [1]          # cover page (1-based). Har PDF ka pehla page skip hoga
Boilerplate_share = 0.5   # line itne % pages pe repeat ho to header/footer maani jayegi


def _norm(line):
    # digits ko # bana do taaki "Page 12" aur "Page 13" same line gini jaye
    return re.sub(r"\d+", "#", line.strip().lower())


def _is_toc(text):
    # TOC me bahut saari lines "Section name . . . . . . 12" jaisi hoti hain
    n = sum(1 for l in text.split("\n") if re.search(r"(?:\.\s*){6,}", l))
    return n >= 5


def load_pages(pdf_path, clean=True, verbose=True):
    """Returns [(page_no, text), ...]. clean=False -> purana tarika (saare pages jaise hain)."""
    Read = PdfReader(pdf_path)
    raw = [(i, (p.extract_text() or "")) for i, p in enumerate(Read.pages, start=1)]

    if not clean:
        return [(i, t.strip()) for i, t in raw if t.strip()]

    # ---- repeated lines (header/footer) dhoondho ----
    counts = {}
    for _, text in raw:
        for line in {_norm(l) for l in text.split("\n") if l.strip()}:
            counts[line] = counts.get(line, 0) + 1
    n = len(raw)
    boiler = {l for l, c in counts.items() if n >= 5 and c >= Boilerplate_share * n}

    pages, skipped_toc = [], []
    for page_no, text in raw:
        if page_no in Skip_pages:
            continue
        if _is_toc(text):
            skipped_toc.append(page_no)
            continue
        kept = [l for l in text.split("\n") if _norm(l) not in boiler]
        text = "\n".join(kept).strip()
        if text:
            pages.append((page_no, text))

    if verbose:
        print(f"  cleaning: skipped cover {Skip_pages}, contents pages {skipped_toc}, "
              f"removed {len(boiler)} repeated header/footer line pattern(s)")
        for b in list(boiler)[:3]:
            print("    repeated line:", b[:90])
    return pages
