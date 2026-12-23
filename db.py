# ---------------------------------------------------------
# Database layer (SQLAlchemy). Local me SQLite, deploy pe DATABASE_URL se Neon/TiDB/MySQL/Postgres.
#
# Tables:
#   users          -> username + password HASH (plain password kabhi save nahi hota)
#   conversations  -> har user ki alag chats
#   messages       -> har chat ke messages
#   chat_logs      -> analytics + feedback (user_id ke saath; guest ka user_id NULL)
# Har query user_id se filter hoti hai, taaki ek user dusre ka data na dekh paye.
# ---------------------------------------------------------
import os
import json
from datetime import datetime, timedelta, timezone

import sqlalchemy as sa

SQLITE_FILE = "datamentor.db"      # DATABASE_URL set na ho to ye local file use hogi

_engine = None
_meta = sa.MetaData()


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


users = sa.Table(
    "users", _meta,
    sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
    sa.Column("username", sa.String(32), unique=True, nullable=False),
    sa.Column("password_hash", sa.String(255), nullable=False),
    sa.Column("created_at", sa.DateTime),
    sa.Column("failed_attempts", sa.Integer, nullable=False, default=0),
    sa.Column("locked_until", sa.DateTime, nullable=True),
    mysql_charset="utf8mb4", mysql_engine="InnoDB",
)

conversations = sa.Table(
    "conversations", _meta,
    sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
    sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id"), nullable=False, index=True),
    sa.Column("title", sa.String(120)),
    sa.Column("created_at", sa.DateTime),
    sa.Column("updated_at", sa.DateTime),
    mysql_charset="utf8mb4", mysql_engine="InnoDB",
)

messages = sa.Table(
    "messages", _meta,
    sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
    sa.Column("conversation_id", sa.Integer, sa.ForeignKey("conversations.id"), nullable=False, index=True),
    sa.Column("role", sa.String(16), nullable=False),
    sa.Column("content", sa.Text, nullable=False),
    sa.Column("log_id", sa.Integer, nullable=True),
    sa.Column("created_at", sa.DateTime),
    mysql_charset="utf8mb4", mysql_engine="InnoDB",
)

chat_logs = sa.Table(
    "chat_logs", _meta,
    sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
    sa.Column("user_id", sa.Integer, nullable=True, index=True),
    sa.Column("conversation_id", sa.Integer, nullable=True, index=True),
    sa.Column("question", sa.Text),
    sa.Column("answer", sa.Text),
    sa.Column("sources", sa.Text),
    sa.Column("top_score", sa.Float),
    sa.Column("answered", sa.Integer),
    sa.Column("feedback", sa.Integer, default=0),
    sa.Column("created_at", sa.DateTime),
    mysql_charset="utf8mb4", mysql_engine="InnoDB",
)


# ---------------- Engine ----------------
def _normalize(url):
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        url = "postgresql+psycopg2://" + url[len("postgresql://"):]
    if url.startswith("mysql://"):
        url = "mysql+pymysql://" + url[len("mysql://"):]
    return url


def build_engine_args(url):
    """URL se (normalized url, create_engine kwargs) banata hai. Alag function taaki bina connect kiye test ho sake."""
    url = _normalize(url)
    kwargs = {"pool_pre_ping": True}
    if url.startswith("sqlite"):
        kwargs["connect_args"] = {"check_same_thread": False}
        return url, kwargs

    kwargs["pool_recycle"] = 300          # serverless DBs idle connections band kar dete hain

    if url.startswith("mysql+pymysql"):
        parsed = sa.engine.make_url(url)
        connect_args = {"charset": "utf8mb4"}
        remote = parsed.host not in (None, "", "localhost", "127.0.0.1")
        ssl_in_url = any(k.startswith("ssl") for k in parsed.query)
        # Remote MySQL (TiDB, Aiven, ...) pe TLS zaruri hota hai. Local MySQL pe nahi lagta.
        if remote and not ssl_in_url and os.getenv("DATABASE_SSL", "").lower() != "off":
            import certifi
            connect_args["ssl"] = {"ca": os.getenv("DATABASE_SSL_CA") or certifi.where()}
        kwargs["connect_args"] = connect_args
    return url, kwargs


def get_engine():
    global _engine
    if _engine is None:
        url, kwargs = build_engine_args(os.getenv("DATABASE_URL") or ("sqlite:///" + SQLITE_FILE))
        _engine = sa.create_engine(url, **kwargs)
        _meta.create_all(_engine)
    return _engine


def reset_engine():
    """Sirf tests ke liye."""
    global _engine
    if _engine is not None:
        _engine.dispose()
    _engine = None


# ---------------- Users ----------------
def create_user(username, password_hash):
    """Naya user banata hai. Username le liya gaya ho to None return karta hai."""
    try:
        with get_engine().begin() as conn:
            r = conn.execute(users.insert().values(
                username=username, password_hash=password_hash,
                created_at=utcnow(), failed_attempts=0))
            return r.inserted_primary_key[0]
    except sa.exc.IntegrityError:
        return None


def get_user(username):
    with get_engine().connect() as conn:
        row = conn.execute(sa.select(users).where(users.c.username == username)).mappings().first()
    return dict(row) if row else None


def record_login_failure(user_id, max_attempts, lock_minutes):
    with get_engine().begin() as conn:
        n = conn.execute(sa.select(users.c.failed_attempts).where(users.c.id == user_id)).scalar() or 0
        n += 1
        values = {"failed_attempts": n}
        if n >= max_attempts:
            values = {"failed_attempts": 0, "locked_until": utcnow() + timedelta(minutes=lock_minutes)}
        conn.execute(users.update().where(users.c.id == user_id).values(**values))


def reset_login_failures(user_id):
    with get_engine().begin() as conn:
        conn.execute(users.update().where(users.c.id == user_id).values(failed_attempts=0, locked_until=None))


# ---------------- Conversations ----------------
def create_conversation(user_id, title):
    now = utcnow()
    with get_engine().begin() as conn:
        r = conn.execute(conversations.insert().values(
            user_id=user_id, title=(title or "New chat")[:120], created_at=now, updated_at=now))
        return r.inserted_primary_key[0]


def list_conversations(user_id, limit=15):
    with get_engine().connect() as conn:
        rows = conn.execute(
            sa.select(conversations.c.id, conversations.c.title)
            .where(conversations.c.user_id == user_id)
            .order_by(conversations.c.updated_at.desc(), conversations.c.id.desc())
            .limit(limit)
        ).mappings().all()
    return [dict(r) for r in rows]


def _owns(conn, conv_id, user_id):
    return conn.execute(
        sa.select(conversations.c.id).where(
            sa.and_(conversations.c.id == conv_id, conversations.c.user_id == user_id))
    ).first() is not None


def get_messages(conv_id, user_id):
    """Chat ke messages. Chat is user ki nahi hai to None."""
    with get_engine().connect() as conn:
        if not _owns(conn, conv_id, user_id):
            return None
        rows = conn.execute(
            sa.select(messages.c.role, messages.c.content, messages.c.log_id)
            .where(messages.c.conversation_id == conv_id).order_by(messages.c.id)
        ).mappings().all()
    return [dict(r) for r in rows]


def add_message(conv_id, role, content, log_id=None):
    now = utcnow()
    with get_engine().begin() as conn:
        conn.execute(messages.insert().values(
            conversation_id=conv_id, role=role, content=content, log_id=log_id, created_at=now))
        conn.execute(conversations.update().where(conversations.c.id == conv_id).values(updated_at=now))


def delete_conversation(conv_id, user_id):
    with get_engine().begin() as conn:
        if not _owns(conn, conv_id, user_id):
            return False
        conn.execute(messages.delete().where(messages.c.conversation_id == conv_id))
        conn.execute(chat_logs.delete().where(sa.and_(chat_logs.c.conversation_id == conv_id,
                                                      chat_logs.c.user_id == user_id)))
        conn.execute(conversations.delete().where(conversations.c.id == conv_id))
    return True


def delete_account(user_id):
    """User ka account aur uska saara data hata deta hai."""
    with get_engine().begin() as conn:
        conv_ids = [r[0] for r in conn.execute(
            sa.select(conversations.c.id).where(conversations.c.user_id == user_id)).all()]
        if conv_ids:
            conn.execute(messages.delete().where(messages.c.conversation_id.in_(conv_ids)))
        conn.execute(chat_logs.delete().where(chat_logs.c.user_id == user_id))
        conn.execute(conversations.delete().where(conversations.c.user_id == user_id))
        conn.execute(users.delete().where(users.c.id == user_id))


# ---------------- Logs and feedback ----------------
def log_chat(question, result, user_id=None, conversation_id=None):
    src = [f"{s['source']} p{s['page']}" for s in result.get("sources", [])]
    with get_engine().begin() as conn:
        r = conn.execute(chat_logs.insert().values(
            user_id=user_id, conversation_id=conversation_id, question=question, answer=result["answer"],
            sources=json.dumps(src), top_score=result.get("top_score"), answered=result.get("answered"),
            feedback=0, created_at=utcnow()))
        return r.inserted_primary_key[0]


def set_feedback(log_id, value, user_id=None):
    """value: 1 = thumbs up, -1 = thumbs down. Sirf apni hi chat pe feedback de sakte ho."""
    owner = chat_logs.c.user_id.is_(None) if user_id is None else (chat_logs.c.user_id == user_id)
    with get_engine().begin() as conn:
        conn.execute(chat_logs.update().where(sa.and_(chat_logs.c.id == log_id, owner)).values(feedback=value))


def get_stats(user_id):
    with get_engine().connect() as conn:
        def count(*conds):
            return conn.execute(sa.select(sa.func.count()).select_from(chat_logs)
                                .where(sa.and_(chat_logs.c.user_id == user_id, *conds))).scalar() or 0
        total = count()
        up = count(chat_logs.c.feedback == 1)
        down = count(chat_logs.c.feedback == -1)
    return {"total": total, "up": up, "down": down}
