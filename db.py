# ---------------------------------------------------------
# Har question-answer SQLite me save hota hai + 👍/👎 feedback.
# Isse baad me analytics kar sakte ho (kaunse questions unanswered rahe, etc.)
# ---------------------------------------------------------
import sqlite3
import json
from config import DB_FILE


def get_conn():
    conn = sqlite3.connect(DB_FILE)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS chat_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            question TEXT,
            answer TEXT,
            sources TEXT,
            top_score REAL,
            answered INTEGER,
            feedback INTEGER DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    return conn


def log_chat(question, result):
    conn = get_conn()
    src = [f"{s['source']} p{s['page']}" for s in result["sources"]]
    cur = conn.execute(
        "INSERT INTO chat_logs (question, answer, sources, top_score, answered) VALUES (?,?,?,?,?)",
        (question, result["answer"], json.dumps(src), result["top_score"], result["answered"])
    )
    conn.commit()
    log_id = cur.lastrowid
    conn.close()
    return log_id


def set_feedback(log_id, value):
    """value: 1 = 👍, -1 = 👎"""
    conn = get_conn()
    conn.execute("UPDATE chat_logs SET feedback = ? WHERE id = ?", (value, log_id))
    conn.commit()
    conn.close()


def get_stats():
    """Sidebar ke stats ke liye: total, answered %, 👍, 👎"""
    conn = get_conn()
    total = conn.execute("SELECT COUNT(*) FROM chat_logs").fetchone()[0]
    answered = conn.execute("SELECT COUNT(*) FROM chat_logs WHERE answered = 1").fetchone()[0]
    up = conn.execute("SELECT COUNT(*) FROM chat_logs WHERE feedback = 1").fetchone()[0]
    down = conn.execute("SELECT COUNT(*) FROM chat_logs WHERE feedback = -1").fetchone()[0]
    conn.close()
    pct = round(100 * answered / total) if total else 0
    return {"total": total, "answered_pct": pct, "up": up, "down": down}
