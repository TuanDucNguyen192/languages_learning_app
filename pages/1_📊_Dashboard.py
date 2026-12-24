import streamlit as st

import db as database

lang = st.session_state.get("current_lang", "en")
LANG_LABEL = "🇬🇧 Tiếng Anh" if lang == "en" else "🇨🇳 Tiếng Trung"

st.title("Tổng quan")
st.caption(f"Đang học {LANG_LABEL}")

try:
    s = database.stats(lang)
except Exception as e:
    st.error(f"Lỗi tải thống kê: {e}")
    st.stop()

c1, c2, c3, c4 = st.columns(4)
c1.metric("⏰ Thẻ đến hạn", s["due"])
c2.metric("✨ Từ chưa học", s["newCards"])
c3.metric("✅ Từ đã thuộc", s["learned"])
c4.metric("🔥 Từ nhớ lâu (≥21 ngày)", s["mature"])

c1, c2, c3 = st.columns(3)
c1.metric("📖 Tổng từ vựng", s["totalWords"])
c2.metric("🗂️ Số phần học", s["totalDecks"])
c3.metric("Hôm nay đã ôn", f"{s['todayReviews']} thẻ ({s['todayCorrect']} đúng)")

st.divider()

st.subheader("Tiến độ theo chủ đề")
try:
    topics = database.list_topics(lang)
except Exception as e:
    st.error(str(e))
    st.stop()

if not topics:
    st.info("Chưa có chủ đề nào. Vào **Kho từ vựng** để tạo hoặc import.")
else:
    # Dem tu theo chu de
    all_words = database.list_words(lang)
    by_topic = {}
    for w in all_words:
        by_topic.setdefault(w.get("topic_name_vi", "—"), 0)
        by_topic[w.get("topic_name_vi", "—")] += 1

    for t in topics:
        count = by_topic.get(t["name_vi"], 0)
        st.markdown(
            f"{t.get('icon','📘')} **{t['name_vi']}** &nbsp;&nbsp;"
            f"<span class='badge'>{count} từ</span>",
            unsafe_allow_html=True,
        )
