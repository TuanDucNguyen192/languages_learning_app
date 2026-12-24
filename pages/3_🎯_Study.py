import streamlit as st

import db as database
from speech import tts_html

lang = st.session_state.get("current_lang", "en")
speech_lang = "en-US" if lang == "en" else "zh-CN"
st.title(f"Học thẻ {'🇬🇧' if lang == 'en' else '🇨🇳'}")

# Session state
if "study_queue" not in st.session_state:
    st.session_state.study_queue = None
if "study_idx" not in st.session_state:
    st.session_state.study_idx = 0
if "study_flipped" not in st.session_state:
    st.session_state.study_flipped = False
if "study_done" not in st.session_state:
    st.session_state.study_done = 0

c1, c2, c3 = st.columns([2, 1.4, 1.2])
mode = c1.selectbox("Chế độ", {"mixed": "Trộn (đến hạn + mới)", "due": "Chỉ đến hạn", "new": "Chỉ thẻ mới", "all": "Tất cả"})
direction = c2.selectbox("Chiều", {"en_vi": "Ngoại ngữ → Việt", "vi_en": "Việt → Ngoại ngữ"})
n = c3.number_input("Số thẻ", min_value=5, max_value=100, value=20, step=5)

if c3.button("↻ Tải thẻ", type="primary"):
    try:
        st.session_state.study_queue = database.get_queue(
            lang, mode=mode, direction="en_vi", limit=int(n)
        )
        st.session_state.study_idx = 0
        st.session_state.study_flipped = False
        st.session_state.study_done = 0
    except Exception as e:
        st.error(str(e))

queue = st.session_state.study_queue
if not queue:
    st.info("Bấm **↻ Tải thẻ** để bắt đầu phiên học.")
    st.stop()

if st.session_state.study_idx >= len(queue):
    done = st.session_state.study_done
    st.success(f"🎉 Hoàn thành phiên học! Đã ôn {done} thẻ.")
    st.session_state.study_queue = None
    st.stop()

card = queue[st.session_state.study_idx]
w = card["words"]

# ---------- The ----------
st.markdown(
    f"""
    <div style="background:linear-gradient(160deg,#1a2740,#131c2e);border:1px solid #26334d;
                border-radius:22px;padding:38px 30px;text-align:center;margin:12px 0;">
      <div style="font-size:42px;font-weight:700;letter-spacing:-1px;">{w['term']}</div>
      {f"<div class='pinyin' style='font-size:17px;margin-top:8px'>{w.get('pinyin') or ''}</div>" if lang == "zh" and w.get("pinyin") else ""}
      {f"<div style='color:#4f8cff;margin-top:8px'>{w.get('phonetic') or ''}</div>" if w.get("phonetic") else ""}
      <div style="color:#8ea0bf;font-size:12px;margin-top:22px">Nhấn nút bên dưới để xem nghĩa</div>
    </div>
    """,
    unsafe_allow_html=True,
)

c1, c2, c3 = st.columns(3)
c1.button("🔊 Nghe", key="speak_word", use_container_width=True)
with c1:
    if st.button("🔊 Nghe lại", key="speak2"):
        pass
# nut nghe thuc hien bang tts component khi lat the
if c2.button("👁 Xem đáp án", type="primary", use_container_width=True):
    st.session_state.study_flipped = True

if st.session_state.study_flipped:
    meaning = w.get("meaning_vi") or w.get("meaning_en") or "—"
    st.markdown(
        f"""
        <div style="background:rgba(34,197,94,0.08);border:1px solid rgba(34,197,94,0.25);
                    border-radius:16px;padding:22px;text-align:center;margin:8px 0;">
          <div style="font-size:24px;font-weight:700;color:#a8e6c0">{meaning}</div>
          {f"<div class='pinyin' style='margin-top:6px'>{w.get('pinyin') or ''}</div>" if lang == "zh" else ""}
          {f"<div style='font-style:italic;margin-top:12px'>{w.get('example_en') or ''}</div>" if w.get('example_en') else ""}
          {f"<div class='muted' style='font-size:13px;margin-top:4px'>{w.get('example_vi') or ''}</div>" if w.get('example_vi') else ""}
          {f"<div class='muted small' style='margin-top:10px'>🔗 {w.get('collocation')}</div>" if w.get('collocation') else ""}
        </div>
        """,
        unsafe_allow_html=True,
    )
    tts_html(w["term"], lang=speech_lang, rate=0.85 if lang == "zh" else 0.92, autoplay=True, height=1)

    st.markdown("##### Chấm mức nhớ")
    g1, g2, g3, g4 = st.columns(4)
    grades = [
        (0, "❌ Quên", "g0"),
        (3, "🤔 Khó", "g3"),
        (4, "🙂 Được", "g4"),
        (5, "😄 Dễ", "g5"),
    ]
    clicked_grade = None
    for (grade, label, key), col in zip(grades, (g1, g2, g3, g4)):
        if col.button(label, key=key, use_container_width=True):
            clicked_grade = grade

    if clicked_grade is not None:
        try:
            database.review_card(card["id"], clicked_grade)
            st.session_state.study_done += 1
            st.session_state.study_idx += 1
            st.session_state.study_flipped = False
            st.cache_data.clear()
            st.rerun()
        except Exception as e:
            st.error(str(e))

st.caption(f"Thẻ {st.session_state.study_idx + 1}/{len(queue)} · đã ôn {st.session_state.study_done}")
