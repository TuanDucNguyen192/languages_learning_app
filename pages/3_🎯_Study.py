import streamlit as st

import db as database
from speech import tts_html
from ui import lang_switch

lang = lang_switch()
speech_lang = "en-US" if lang == "en" else "zh-CN"
st.title(f"Học thẻ {'🇬🇧' if lang == 'en' else '🇨🇳'}")

# Session state
for k, v in {
    "study_queue": None,
    "study_idx": 0,
    "study_flipped": False,
    "study_done": 0,
    "study_last_card": None,
}.items():
    st.session_state.setdefault(k, v)

MODE_OPTS = {
    "mixed": "Trộn (đến hạn + mới)",
    "due": "Chỉ thẻ đến hạn",
    "new": "Chỉ thẻ mới",
    "all": "Tất cả",
}
DIR_OPTS = {"en_vi": "Ngoại ngữ → Việt", "vi_en": "Việt → Ngoại ngữ"}

c1, c2, c3 = st.columns([2, 1.4, 1.4])
mode = c1.selectbox("Chế độ", list(MODE_OPTS.keys()), format_func=MODE_OPTS.get)
direction = c2.selectbox("Chiều", list(DIR_OPTS.keys()), format_func=DIR_OPTS.get)
n = c3.number_input("Số thẻ", min_value=5, max_value=100, value=20, step=5)

if c3.button("↻ Tải thẻ", type="primary", use_container_width=True):
    try:
        st.session_state.study_queue = database.get_queue(
            lang, mode=mode, direction=direction, limit=int(n)
        )
        st.session_state.study_idx = 0
        st.session_state.study_flipped = False
        st.session_state.study_done = 0
        st.session_state.study_last_card = None
        if not st.session_state.study_queue:
            st.session_state.study_loaded_empty = True
    except Exception as e:
        st.error(f"Lỗi tải thẻ: {e}")

queue = st.session_state.study_queue
if not queue:
    if st.session_state.get("study_loaded_empty"):
        st.warning(
            "📭 **Không có thẻ nào trong phạm vi này.**\n\n"
            "Có 2 cách để có từ vựng:\n"
            "1. **Kho từ vựng → 📥 Nhập từ vựng** (dán CSV hoặc nhập từng từ)\n"
            "2. Chạy migration chuyển dữ liệu từ bản local:\n"
            "   `.venv\\Scripts\\python.exe migrate_sqlite_to_supabase.py`"
        )
        st.session_state.study_loaded_empty = False
    else:
        st.info("Bấm **↻ Tải thẻ** để bắt đầu phiên học.")
    st.stop()

if st.session_state.study_idx >= len(queue):
    st.success(f"🎉 Hoàn thành phiên học! Đã ôn {st.session_state.study_done} thẻ.")
    st.session_state.study_queue = None
    st.stop()

card = queue[st.session_state.study_idx]
w = card.get("words") or {}
term = w.get("term", "")
show_term = term if direction == "en_vi" else (w.get("meaning_vi") or w.get("meaning_en") or term)

# ---------- Thẻ ----------
st.markdown(
    f"""
    <div style="background:linear-gradient(160deg,#1a2740,#131c2e);border:1px solid #26334d;
                border-radius:22px;padding:38px 30px;text-align:center;margin:12px 0;">
      <div style="font-size:42px;font-weight:700;letter-spacing:-1px;">{show_term}</div>
      {f"<div class='pinyin' style='font-size:17px;margin-top:8px'>{w.get('pinyin')}</div>" if lang == "zh" and w.get("pinyin") else ""}
      {f"<div style='color:#4f8cff;margin-top:8px'>{w.get('phonetic')}</div>" if w.get("phonetic") else ""}
      <div style="color:#8ea0bf;font-size:12px;margin-top:22px">Nghe rồi bấm Xem đáp án để chấm</div>
    </div>
    """,
    unsafe_allow_html=True,
)

# Nút nghe: đặt cờ "speak_once", render tts ở dưới rồi xoá cờ
if st.button("🔊 Nghe phát âm", use_container_width=True):
    st.session_state["study_speak_once"] = show_term

c1, c2 = st.columns(2)
if c1.button("👁 Xem đáp án", type="primary", use_container_width=True):
    st.session_state.study_flipped = True
    st.rerun()

if st.session_state.study_flipped:
    meaning = w.get("meaning_vi") or w.get("meaning_en") or "—"
    back_term = term if direction == "en_vi" else show_term
    st.markdown(
        f"""
        <div style="background:rgba(34,197,94,0.08);border:1px solid rgba(34,197,94,0.25);
                    border-radius:16px;padding:22px;text-align:center;margin:8px 0;">
          <div style="font-size:24px;font-weight:700;color:#a8e6c0">{meaning}</div>
          {f"<div style='font-size:18px;letter-spacing:1px;margin-top:8px'>{term}</div>" if direction == "vi_en" else ""}
          {f"<div class='pinyin' style='margin-top:6px'>{w.get('pinyin')}</div>" if lang == "zh" and w.get("pinyin") else ""}
          {f"<div style='font-style:italic;margin-top:12px'>{w.get('example_en')}</div>" if w.get("example_en") else ""}
          {f"<div class='muted' style='font-size:13px;margin-top:4px'>{w.get('example_vi')}</div>" if w.get("example_vi") else ""}
          {f"<div class='muted' style='font-size:12px;margin-top:10px'>🔗 {w.get('collocation')}</div>" if w.get("collocation") else ""}
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("##### Chấm mức nhớ")
    g1, g2, g3, g4 = st.columns(4)
    grades = [(0, "❌ Quên", "g0"), (3, "🤔 Khó", "g3"), (4, "🙂 Được", "g4"), (5, "😄 Dễ", "g5")]
    clicked_grade = None
    for (grade, label, key), col in zip(grades, (g1, g2, g3, g4)):
        if col.button(label, key=key, use_container_width=True):
            clicked_grade = grade

    if clicked_grade is not None:
        try:
            database.review_card(card["id"], clicked_grade)
            st.session_state.study_done += 1
            if clicked_grade <= 2:
                # Thẻ quên: đẩy về cuối hàng đợi để gặp lại trong phiên (như bản Node)
                st.session_state.study_queue.append(card)
            st.session_state.study_idx += 1
            st.session_state.study_flipped = False
            st.session_state.study_last_card = None
            st.cache_data.clear()
            st.rerun()
        except Exception as e:
            st.error(f"Lỗi chấm thẻ: {e}")

# ---------- TTS ----------
# 1) Phát 1 lần khi sang thẻ mới
if st.session_state.study_last_card != card["id"] and st.session_state.study_flipped is False:
    tts_html(show_term, lang=speech_lang, rate=0.8 if lang == "zh" else 0.92, autoplay=True, height=1)
    st.session_state.study_last_card = card["id"]

# 2) Phát khi bấm nút Nghe (chỉ 1 lần cho lần bấm hiện tại)
if st.session_state.pop("study_speak_once", None):
    tts_html(show_term, lang=speech_lang, rate=0.8 if lang == "zh" else 0.92, autoplay=True, height=1)

st.caption(f"Thẻ {st.session_state.study_idx + 1}/{len(queue)} · đã ôn {st.session_state.study_done}")
