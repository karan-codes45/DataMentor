# ---------------------------------------------------------
# Signup / login. Password kabhi plain text me save nahi hota:
#   PBKDF2-HMAC-SHA256 + har user ka random salt + 600,000 iterations (Python standard library).
# Brute-force se bachne ke liye: 5 galat attempts ke baad account 5 minute ke liye lock.
# ---------------------------------------------------------
import re
import os
import hmac
import base64
import hashlib

import db

ITERATIONS = 600_000
MAX_ATTEMPTS = 5
LOCK_MINUTES = 5
USERNAME_RE = re.compile(r"^[a-z0-9_]{3,20}$")
GENERIC_ERROR = "Invalid username or password."

_b64 = lambda b: base64.b64encode(b).decode("ascii")
_dummy = None


def hash_password(password):
    salt = os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, ITERATIONS)
    return f"pbkdf2_sha256${ITERATIONS}${_b64(salt)}${_b64(dk)}"


def verify_password(stored, password):
    try:
        algo, iterations, salt, expected = stored.split("$")
        if algo != "pbkdf2_sha256":
            return False
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), base64.b64decode(salt), int(iterations))
        return hmac.compare_digest(_b64(dk), expected)
    except Exception:
        return False


def _dummy_hash():
    global _dummy
    if _dummy is None:
        _dummy = hash_password("not-a-real-password")
    return _dummy


def validate(username, password, confirm=None):
    if not USERNAME_RE.match(username):
        return "Username must be 3-20 characters: letters, numbers or underscore."
    if len(password) < 8:
        return "Password must be at least 8 characters."
    if len(password) > 128:
        return "Password is too long (max 128 characters)."
    if password.lower() == username:
        return "Password must be different from the username."
    if confirm is not None and password != confirm:
        return "Passwords do not match."
    return None


def register(username, password, confirm):
    username = (username or "").strip().lower()
    err = validate(username, password or "", confirm)
    if err:
        return None, err
    try:
        user_id = db.create_user(username, hash_password(password))
    except Exception as e:
        print(f"[DataMentor] register error: {e}")
        return None, "Could not create the account right now. Please try again later."
    if user_id is None:
        return None, "That username is already taken."
    return {"id": user_id, "username": username}, None


def login(username, password):
    username = (username or "").strip().lower()
    password = password or ""
    try:
        user = db.get_user(username) if USERNAME_RE.match(username) else None
        if user is None:
            verify_password(_dummy_hash(), password)      # timing se pata na chale ki username hai ya nahi
            return None, GENERIC_ERROR

        if user["locked_until"] and user["locked_until"] > db.utcnow():
            return None, "Too many failed attempts. Please try again in a few minutes."

        if not verify_password(user["password_hash"], password):
            db.record_login_failure(user["id"], MAX_ATTEMPTS, LOCK_MINUTES)
            return None, GENERIC_ERROR

        if user["failed_attempts"] or user["locked_until"]:
            db.reset_login_failures(user["id"])
        return {"id": user["id"], "username": user["username"]}, None
    except Exception as e:
        print(f"[DataMentor] login error: {e}")
        return None, "Could not log in right now. Please try again later."
