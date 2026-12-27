"""Tiện ích UI dùng chung: chuyển ngôn ngữ trên từng trang."""
import streamlit as st

LANG_OPTS = {"en": "🇬🇧 Tiếng Anh", "zh": "🇨🇳 Tiếng Trung"}


def current_lang() -> str:
    return st.session_state.get("current_lang", "en")


def lang_switch():
    """Nút chuyển EN/ZH trên trang. Key widget riêng ('page_lang'),
    không đụng vào key của widget khác → tránh StreamlitWidgetAlreadyInstantiatedError."""
    cur = current_lang()
    # Gán giá trị cho widget TRƯỚC khi widget được tạo (quy tắc Streamlit)
    st.session_state["page_lang"] = cur
    choice = st.radio(
        "Ngôn ngữ trang",
        list(LANG_OPTS.keys()),
        format_func=LANG_OPTS.get,
        horizontal=True,
        label_visibility="collapsed",
        key="page_lang",
    )
    if choice != cur:
        st.session_state["current_lang"] = choice
        st.rerun()
    return cur


def lang_flag() -> str:
    return "🇬🇧" if current_lang() == "en" else "🇨🇳"
