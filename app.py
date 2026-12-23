# ---------------------------------------------------------
# DataMentor - Streamlit chat UI
# Run:  python -m streamlit run app.py
# API key .env file se aati hai (GEMINI_API_KEY=...), UI me nahi poochhi jaati.
# ---------------------------------------------------------
import os
import time
import html
import streamlit as st

st.set_page_config(
    page_title="DataMentor",
    page_icon="📊",
    layout="centered",
    initial_sidebar_state="expanded",
)

# .env file load karo (python-dotenv)
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

MAX_QUESTIONS = 30   # ek browser session me max sawaal (public demo me API quota bachane ke liye)
GUEST_QUESTIONS = 5  # guest ke liye kam limit


def get_api_key():
    key = os.getenv("GEMINI_API_KEY")          # .env ya Streamlit Cloud secrets (env var ban jata hai)
    if key:
        return key
    try:
        return st.secrets.get("GEMINI_API_KEY")
    except Exception:
        return None


Api_key = get_api_key()

# Empty screen pe ye cards dikhte hain. Apne topics se badal lo.
EXAMPLES = [
    ("🧹", "What is data cleaning?"),
    ("📐", "What is the difference between mean and median?"),
    ("🧮", "What is a pivot table?"),
    ("🗄️", "Why do we use SQL in data analysis?"),
]

# Sidebar ke "Quick topics" (click karte hi question chal jata hai)
TOPICS = [
    ("🧹", "Data cleaning", "How do I clean messy data in pandas?"),
    ("🕳️", "Missing values", "How should I handle missing values?"),
    ("📉", "Outliers", "How do I detect and treat outliers?"),
    ("🗄️", "SQL queries", "How do I get the top N rows per group in SQL?"),
    ("📊", "Power BI & DAX", "How do I calculate year over year growth in DAX?"),
    ("📈", "Statistics", "Which statistical test should I use to compare two groups?"),
]

# ---------------- CSS ----------------
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, .stApp,
.stApp *:not([data-testid="stIconMaterial"]):not([class*="material"]) { font-family: 'Inter', sans-serif; }
#MainMenu, footer { visibility: hidden; }
[data-testid="stDecoration"], [data-testid="stToolbarActions"], [data-testid="stMainMenu"],
[data-testid="stAppDeployButton"] { display: none; }
/* Sidebar kholne wala arrow hamesha dikhna chahiye */
[data-testid="stExpandSidebarButton"], [data-testid="stSidebarCollapseButton"] button {
    border-radius: 10px; background: rgba(255,255,255,.07); color: #e5e7eb;
}
[data-testid="stExpandSidebarButton"]:hover { background: rgba(139,92,246,.3); }
header[data-testid="stHeader"] { background: transparent; }

/* Background glow */
.stApp {
    background:
        radial-gradient(900px 500px at 10% -10%, rgba(99,102,241,.28), transparent 60%),
        radial-gradient(800px 500px at 100% 0%, rgba(236,72,153,.18), transparent 55%),
        radial-gradient(700px 500px at 50% 115%, rgba(14,165,233,.14), transparent 60%),
        #0b0f1a;
}
.block-container { max-width: 860px; padding-top: 2rem; padding-bottom: 8rem; }

/* Sidebar */
[data-testid="stSidebar"] {
    background: rgba(15,20,35,.78);
    backdrop-filter: blur(16px);
    border-right: 1px solid rgba(255,255,255,.06);
}
.brand { display:flex; align-items:center; gap:.75rem; margin-bottom:1rem; }
.logo {
    width:42px; height:42px; border-radius:12px; display:flex; align-items:center; justify-content:center;
    font-size:1.3rem; background: linear-gradient(135deg,#6366f1,#8b5cf6 55%,#ec4899);
    box-shadow: 0 6px 18px rgba(139,92,246,.4);
}
.brand-name { font-weight:800; font-size:1.15rem; line-height:1.1; }
.brand-sub  { font-size:.75rem; color:#9ca3af; }
.status {
    display:inline-flex; align-items:center; gap:.4rem; font-size:.75rem; padding:.25rem .65rem;
    border-radius:999px; background: rgba(34,197,94,.12); border:1px solid rgba(34,197,94,.35); color:#86efac;
}
.status .dot { width:7px; height:7px; border-radius:50%; background:#22c55e; box-shadow:0 0 8px #22c55e; }
.kb {
    margin-top:1rem; padding:.8rem .9rem; border-radius:14px; font-size:.82rem; color:#cbd5e1;
    background: rgba(255,255,255,.04); border:1px solid rgba(255,255,255,.07);
}
.kb b { color:#fff; }
.side-title { font-size:.7rem; letter-spacing:.12em; text-transform:uppercase; color:#6b7280; margin:1.2rem 0 .5rem; }
.stat-grid { display:grid; grid-template-columns:1fr 1fr; gap:.6rem; }
.stat {
    padding:.7rem .8rem; border-radius:14px; background: rgba(255,255,255,.04);
    border:1px solid rgba(255,255,255,.07);
}
.stat .num { font-size:1.45rem; font-weight:800; background: linear-gradient(135deg,#a78bfa,#f472b6); -webkit-background-clip:text; background-clip:text; color:transparent; }
.stat .lbl { font-size:.72rem; color:#9ca3af; }

/* Hero (empty state) */
.hero { text-align:center; padding: 2.2rem 0 1.4rem; animation: rise .6s ease both; }
.hero-badge {
    display:inline-block; font-size:.78rem; padding:.3rem .8rem; border-radius:999px; margin-bottom:1.1rem;
    background: rgba(139,92,246,.14); border:1px solid rgba(139,92,246,.4); color:#c4b5fd;
}
.hero-title { font-size:2.7rem; font-weight:800; line-height:1.12; letter-spacing:-.02em; }
.grad { background: linear-gradient(90deg,#818cf8,#c084fc 45%,#f472b6); -webkit-background-clip:text; background-clip:text; color:transparent; }
.hero-sub { margin:.9rem auto 0; max-width:560px; color:#9ca3af; font-size:1.02rem; line-height:1.6; }
.pills { display:flex; justify-content:center; flex-wrap:wrap; gap:.5rem; margin-top:1.3rem; }
.pills span {
    font-size:.8rem; padding:.35rem .8rem; border-radius:999px; color:#cbd5e1;
    background: rgba(255,255,255,.05); border:1px solid rgba(255,255,255,.1);
}
.try { text-align:center; color:#6b7280; font-size:.75rem; letter-spacing:.12em; text-transform:uppercase; margin:1.2rem 0 .8rem; }

/* Top bar (after chat starts) */
.topbar {
    display:flex; align-items:center; gap:.8rem; padding:.8rem 1rem; border-radius:16px; margin-bottom:1.2rem;
    background: rgba(255,255,255,.04); border:1px solid rgba(255,255,255,.08); backdrop-filter: blur(10px);
}
.topbar .t1 { font-weight:700; }
.topbar .t2 { font-size:.78rem; color:#9ca3af; }
.topbar .live { margin-left:auto; }

/* Suggestion cards */
.st-key-suggest .stButton > button {
    width:100%; min-height:78px; padding:1rem 1.1rem; border-radius:16px; justify-content:flex-start; text-align:left;
    background: rgba(255,255,255,.04); border:1px solid rgba(255,255,255,.09); color:#e5e7eb; font-weight:500;
    transition: all .22s ease;
}
.st-key-suggest .stButton > button p { text-align:left; font-size:.95rem; }
.st-key-suggest .stButton > button:hover {
    transform: translateY(-3px); border-color: rgba(139,92,246,.7);
    background: linear-gradient(135deg, rgba(99,102,241,.18), rgba(236,72,153,.12));
    box-shadow: 0 10px 30px rgba(99,102,241,.25);
}

/* Chat messages */
@keyframes rise { from { opacity:0; transform: translateY(10px); } to { opacity:1; transform:none; } }
[data-testid="stChatMessage"] {
    padding: 1rem 1.15rem; margin-bottom: .9rem; border-radius: 18px;
    background: rgba(255,255,255,.04); border: 1px solid rgba(255,255,255,.08);
    backdrop-filter: blur(8px); animation: rise .4s ease both; margin-right: 6%;
}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {
    flex-direction: row-reverse; margin-right: 0; margin-left: 18%;
    background: linear-gradient(135deg, rgba(99,102,241,.32), rgba(139,92,246,.24));
    border-color: rgba(139,92,246,.45);
}
[data-testid="stChatMessageAvatarUser"], [data-testid="stChatMessageAvatarAssistant"] {
    border-radius: 12px; background: linear-gradient(135deg,#6366f1,#ec4899);
    display:flex; align-items:center; justify-content:center;
    font-size:0 !important; color:transparent !important;
}
[data-testid="stChatMessageAvatarUser"] { background: linear-gradient(135deg,#0ea5e9,#6366f1); }
[data-testid="stChatMessageAvatarUser"] *, [data-testid="stChatMessageAvatarAssistant"] * { display:none !important; }
[data-testid="stChatMessageAvatarAssistant"]::after { content:"🤖"; font-size:1.25rem; line-height:1; }
[data-testid="stChatMessageAvatarUser"]::after { content:"🙂"; font-size:1.25rem; line-height:1; }

/* Chips under answers */
.chips { display:flex; flex-wrap:wrap; gap:.4rem; margin-top:.8rem; }
.chip {
    font-size:.74rem; padding:.22rem .65rem; border-radius:999px; color:#c4b5fd;
    background: rgba(139,92,246,.14); border:1px solid rgba(139,92,246,.35);
}
.chip.good { color:#86efac; background: rgba(34,197,94,.12); border-color: rgba(34,197,94,.35); }
.chip.warn { color:#fcd34d; background: rgba(245,158,11,.12); border-color: rgba(245,158,11,.4); }
.chip.time { color:#9ca3af; background: rgba(255,255,255,.05); border-color: rgba(255,255,255,.12); }

/* Passage cards */
.src-card {
    border-left:4px solid #8b5cf6; background: rgba(139,92,246,.09);
    padding:.65rem .9rem; border-radius:10px; margin-bottom:.6rem; font-size:.85rem;
}
.src-title { font-weight:600; }
.badge { display:inline-block; padding:1px 8px; border-radius:999px; font-size:.7rem; margin-left:.4rem; color:#fff; background:#6366f1; }
.badge.high { background:#16a34a; } .badge.weak { background:#d97706; }
.bar { height:6px; border-radius:6px; background: rgba(255,255,255,.12); margin:.4rem 0 .5rem; overflow:hidden; }
.bar > span { display:block; height:100%; background: linear-gradient(90deg,#6366f1,#ec4899); }
.src-text { color:#9ca3af; }
[data-testid="stExpander"] { border-radius:14px; border:1px solid rgba(255,255,255,.08); background: rgba(255,255,255,.02); }

/* Feedback + general buttons */
.stButton > button, .stDownloadButton > button {
    border-radius:12px; border:1px solid rgba(255,255,255,.12); background: rgba(255,255,255,.04); transition: all .2s ease;
}
.stButton > button:hover, .stDownloadButton > button:hover { border-color:#8b5cf6; transform: translateY(-1px); }
[class*="st-key-up_"] button, [class*="st-key-down_"] button { min-height:2rem; padding:.1rem .6rem; }

/* Typing indicator */
.typing { display:flex; align-items:center; gap:6px; padding:.3rem 0; color:#9ca3af; font-size:.85rem; }
.typing span.d { width:9px; height:9px; border-radius:50%; background:#a78bfa; animation: bounce 1.2s infinite ease-in-out; }
.typing span.d:nth-child(2) { animation-delay:.15s; } .typing span.d:nth-child(3) { animation-delay:.3s; }
.typing .lbl { margin-left:.4rem; }
@keyframes bounce { 0%,80%,100% { transform:scale(.6); opacity:.5; } 40% { transform:scale(1); opacity:1; } }

/* Chat input */
[data-testid="stBottom"] > div, [data-testid="stBottomBlockContainer"] { background: transparent; }
[data-testid="stChatInput"] {
    border-radius:18px; border:1px solid rgba(255,255,255,.14); background: rgba(17,24,39,.9);
    backdrop-filter: blur(14px); box-shadow: 0 10px 40px rgba(0,0,0,.4);
}
[data-testid="stChatInput"]:focus-within { border-color:#8b5cf6; box-shadow: 0 0 0 3px rgba(139,92,246,.25), 0 10px 40px rgba(0,0,0,.4); }

/* Notice card */
.notice {
    display:flex; gap:1rem; padding:1.2rem 1.3rem; border-radius:16px; margin-top:1rem;
    background: rgba(245,158,11,.08); border:1px solid rgba(245,158,11,.4);
}
.n-icon { font-size:1.5rem; }
.n-title { font-weight:700; margin-bottom:.3rem; }
.n-body { color:#d1d5db; font-size:.92rem; line-height:1.6; }
.n-body code { background: rgba(255,255,255,.1); padding:1px 6px; border-radius:6px; }

/* Sidebar items */
[data-testid="stSidebar"] .stButton > button {
    justify-content:flex-start; text-align:left; border-radius:12px; padding:.5rem .8rem;
    background: transparent; border:1px solid transparent; color:#cbd5e1; font-weight:500;
}
[data-testid="stSidebar"] .stButton > button p { text-align:left; }
[data-testid="stSidebar"] .stButton > button:hover {
    background: rgba(139,92,246,.14); border-color: rgba(139,92,246,.4); transform:none;
}
.st-key-new_chat button {
    background: linear-gradient(135deg,#6366f1,#8b5cf6 55%,#ec4899) !important; color:#fff !important;
    border:none !important; font-weight:700 !important; justify-content:center !important;
    box-shadow: 0 6px 18px rgba(139,92,246,.35);
}
.st-key-new_chat button p { text-align:center !important; }
.st-key-new_chat button:hover { filter: brightness(1.08); transform: translateY(-1px) !important; }
.recent { display:flex; flex-direction:column; gap:.35rem; }
.recent-item {
    font-size:.8rem; color:#9ca3af; padding:.4rem .6rem; border-radius:10px;
    background: rgba(255,255,255,.03); border:1px solid rgba(255,255,255,.06);
}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

TYPING = (
    '<div class="typing"><span class="d"></span><span class="d"></span><span class="d"></span>'
    '<span class="lbl">Searching...</span></div>'
)


def notice(title, body, icon="⚠️"):
    st.markdown(
        f'<div class="notice"><div class="n-icon">{icon}</div>'
        f'<div><div class="n-title">{title}</div><div class="n-body">{body}</div></div></div>',
        unsafe_allow_html=True,
    )


# ---------------- Login ----------------
from auth import require_login, logout

require_login()
question_limit = GUEST_QUESTIONS if st.session_state.get("is_guest") else MAX_QUESTIONS

# ---------------- Startup checks ----------------
if not Api_key:
    notice(
        "Gemini API key not found",
        "Create a file named <code>.env</code> in the project folder with this line:<br>"
        "<code>GEMINI_API_KEY=your_key_here</code><br>Then restart the app.",
        "🔑",
    )
    st.stop()

try:
    from rag import ask
except FileNotFoundError:
    notice(
        "Search index not built yet",
        "Run <code>python ingest.py</code> once, then restart the app.",
        "📚",
    )
    st.stop()
except Exception as e:
    notice("Could not start the assistant", html.escape(str(e)), "⚠️")
    st.stop()

from db import log_chat, set_feedback, get_stats

# ---------------- State ----------------
if "History" not in st.session_state:
    st.session_state.History = []
if "pending" not in st.session_state:
    st.session_state.pending = None
if "asked" not in st.session_state:
    st.session_state.asked = 0


# ---------------- Helpers ----------------
def set_pending(q):
    st.session_state.pending = q


def give_feedback(log_id, value):
    set_feedback(log_id, value)
    st.toast("Thanks for the feedback!", icon="🙌")


def typewriter(text):
    for word in text.split(" "):
        yield word + " "
        time.sleep(0.015)


def chat_as_text(History):
    lines = ["# DataMentor chat export", ""]
    for m in History:
        who = "You" if m["role"] == "user" else "DataMentor"
        lines.append(f"**{who}:** {m['content']}")
        lines.append("")
    return "\n".join(lines)


# ---------------- Sidebar ----------------
with st.sidebar:
    st.markdown(
        '<div class="brand"><div class="logo">📊</div><div><div class="brand-name">DataMentor</div>'
        '<div class="brand-sub">Data analytics assistant</div></div></div>',
        unsafe_allow_html=True,
    )

    if st.button("＋  New chat", key="new_chat", use_container_width=True):
        st.session_state.History = []
        st.rerun()

    st.button("🚪  Log out", key="logout", on_click=logout, use_container_width=True)

    st.markdown('<div class="side-title">Quick topics</div>', unsafe_allow_html=True)
    for i, (icon, label, q) in enumerate(TOPICS):
        st.button(f"{icon}  {label}", key=f"topic_{i}", use_container_width=True,
                  on_click=set_pending, args=(q,))

    user_qs = [m["content"] for m in st.session_state.History if m["role"] == "user"]
    if user_qs:
        st.markdown('<div class="side-title">This chat</div>', unsafe_allow_html=True)
        items = "".join(
            f'<div class="recent-item">💬 {html.escape(q[:48] + ("…" if len(q) > 48 else ""))}</div>'
            for q in user_qs[-5:][::-1]
        )
        st.markdown(f'<div class="recent">{items}</div>', unsafe_allow_html=True)

    stats = get_stats(None)
    rated = stats["up"] + stats["down"]
    helpful = f"{round(100 * stats['up'] / rated)}%" if rated else "–"
    st.markdown('<div class="side-title">Usage</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="stat-grid">'
        f'<div class="stat"><div class="num">{stats["total"]}</div><div class="lbl">Questions</div></div>'
        f'<div class="stat"><div class="num">{helpful}</div><div class="lbl">Found helpful</div></div>'
        '</div>',
        unsafe_allow_html=True,
    )

    if st.session_state.History:
        st.markdown('<div class="side-title">Chat</div>', unsafe_allow_html=True)
        st.download_button(
            "⬇️  Export chat",
            data=chat_as_text(st.session_state.History),
            file_name="datamentor_chat.md",
            mime="text/markdown",
            use_container_width=True,
        )

# ---------------- Input (screen ke bottom me pin hota hai) ----------------
Typed = st.chat_input("Ask anything about data analytics...")
User_Q = Typed or st.session_state.pending
st.session_state.pending = None

# ---------------- Header ----------------
if len(st.session_state.History) == 0 and not User_Q:
    st.markdown(
        '<div class="hero">'
        '<div class="hero-title">Ask anything about<br><span class="grad">Data Analytics</span></div>'
        '<div class="hero-sub">Clear, practical answers on data cleaning, SQL, Pandas, Power BI, '
        'statistics and more.</div>'
        '<div class="pills"><span>🧹 Data cleaning</span><span>🗄️ SQL &amp; Pandas</span>'
        '<span>📈 EDA &amp; statistics</span><span>📊 Power BI &amp; DAX</span></div></div>'
        '<div class="try">Try asking</div>',
        unsafe_allow_html=True,
    )
    with st.container(key="suggest"):
        cols = st.columns(2)
        for i, (icon, q) in enumerate(EXAMPLES):
            cols[i % 2].button(f"{icon}  {q}", key=f"ex_{i}", use_container_width=True,
                               on_click=set_pending, args=(q,))
else:
    st.markdown(
        '<div class="topbar"><div class="logo">📊</div><div><div class="t1">DataMentor</div>'
        '<div class="t2">Data Analytics Assistant</div></div>'
        '<span class="status live"><span class="dot"></span>Online</span></div>',
        unsafe_allow_html=True,
    )

# ---------------- Chat history ----------------
for i, msg in enumerate(st.session_state.History):
    with st.chat_message(msg["role"]):
        st.write(msg["content"])

        if msg["role"] == "assistant" and msg.get("log_id"):
            b1, b2, _ = st.columns([1, 1, 8])
            b1.button("👍", key=f"up_{i}", on_click=give_feedback, args=(msg["log_id"], 1))
            b2.button("👎", key=f"down_{i}", on_click=give_feedback, args=(msg["log_id"], -1))

# ---------------- New question ----------------
if User_Q and st.session_state.asked >= question_limit:
    notice(
        "Demo limit reached",
        f"You can ask {question_limit} questions per session. "
        + ("Log out and log in to ask more." if st.session_state.get("is_guest") else "Please come back later."),
        "⏳",
    )
    st.stop()

if User_Q:
    with st.chat_message("user"):
        st.write(User_Q)

    with st.chat_message("assistant"):
        ph = st.empty()
        ph.markdown(TYPING, unsafe_allow_html=True)
        try:
            result = ask(User_Q, st.session_state.History, Api_key)
        except Exception as e:
            ph.empty()
            if getattr(e, "busy", False):
                notice("The AI service is busy", "Demand is high right now. Please try again in a moment.", "⏳")
            else:
                notice("Something went wrong", "We couldn't generate an answer. Please try again.", "⚠️")
            st.button("🔄  Try again", key="retry", on_click=set_pending, args=(User_Q,))
            st.stop()
        ph.empty()
        st.write_stream(typewriter(result["answer"]))

    st.session_state.asked += 1
    log_id = log_chat(User_Q, result)

    st.session_state.History.append({"role": "user", "content": User_Q})
    st.session_state.History.append({
        "role": "assistant",
        "content": result["answer"],
        "log_id": log_id,
    })
    st.rerun()
