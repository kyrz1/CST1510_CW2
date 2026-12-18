"""Remember the current user in Streamlit session state."""

import streamlit as st


def init_session() -> None:
    """Make sure the login values exist."""
    if "logged_in" not in st.session_state:
        st.session_state["logged_in"] = False
        st.session_state["username"] = ""
        st.session_state["role"] = ""


def log_in(username: str, role: str) -> None:
    st.session_state["logged_in"] = True
    st.session_state["username"] = username
    st.session_state["role"] = role


def log_out() -> None:
    st.session_state["logged_in"] = False
    st.session_state["username"] = ""
    st.session_state["role"] = ""


def require_login() -> None:
    """Stop a protected page when no user is logged in."""
    init_session()
    if not st.session_state["logged_in"]:
        st.warning("Please log in first: go to the Home page.")
        st.stop()
    st.sidebar.write(f"Logged in as **{st.session_state['username']}**")
