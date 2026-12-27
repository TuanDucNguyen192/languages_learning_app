"""Tiện ích UI dùng chung: hiển thị ngôn ngữ hiện tại trên từng trang.

QUAN TRỌNG: chỉ SIDEBAR (app.py) chứa widget đổi ngôn ngữ. Nếu thêm radio đổi
ngôn ngữ trên trang, hai widget sẽ ghi đè lẫn nhau trong `current_lang` và
ngôn ngữ sẽ tự nhảy về tiếng Anh (đã gặp thật).
"""
import streamlit as st

LANG_OPTS = {"en": "🇬🇧 Tiếng Anh", "zh": "🇨🇳 Tiếng Trung"}


def current_lang() -> str:
    return st.session_state.get("current_lang", "en")


def lang_switch():
    """Hiển thị ngôn ngữ đang học (KHÔNG phải widget — đổi ngôn ngữ ở sidebar).
    Trả về mã ngôn ngữ hiện tại ('en' | 'zh')."""
    cur = current_lang()
    other = LANG_OPTS["zh"] if cur == "en" else LANG_OPTS["en"]
    st.markdown(
        f"🌐 Đang học: <b>{LANG_OPTS[cur]}</b> "
        f"<span class='muted'>(đổi ngôn ngữ ở sidebar ←)</span>",
        unsafe_allow_html=True,
    )
    return cur


def lang_flag() -> str:
    return "🇬🇧" if current_lang() == "en" else "🇨🇳"
