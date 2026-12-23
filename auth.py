# ---------------------------------------------------------
# Simple login: ek shared username + password.
# Values .env ya Streamlit secrets se aati hain (APP_USERNAME, APP_PASSWORD), code me nahi likhni.
# ---------------------------------------------------------
import os
import hmac
import time
import streamlit as st


def _setting(name):
    value = os.getenv(name)
    if value:
        return value
    try:
        return st.secrets.get(name)
    except Exception:
        return None


def _same(a, b):
    return hmac.compare_digest(a.encode("utf-8"), str(b).encode("utf-8"))


def require_login():
    """Login nahi hua to form dikhata hai aur baaki app ko rok deta hai."""
    if st.session_state.get("logged_in"):
        return

    user, password = _setting("APP_USERNAME"), _setting("APP_PASSWORD")
    st.title("📊 DataMentor")
    with st.form("login"):
        typed_user = st.text_input("Username")
        typed_password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Log in", use_container_width=True)

    if st.button("Continue as guest", use_container_width=True):
        st.session_state.logged_in = True
        st.session_state.is_guest = True
        st.rerun()

    if submitted and not (user and password):
        st.error("Login is not set up yet. You can continue as guest.")
    elif submitted:
        user_ok = _same(typed_user, user)
        password_ok = _same(typed_password, password)
        if user_ok and password_ok:
            st.session_state.logged_in = True
            st.session_state.is_guest = False
            st.rerun()
        time.sleep(1)   # baar-baar guess karna thoda slow ho jaye
        st.error("Wrong username or password.")

    st.stop()


def logout():
    st.session_state.logged_in = False
    st.session_state.History = []
    st.session_state.pending = None
