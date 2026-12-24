import streamlit as st

import db as database
from speech import tts_html

lang = st.session_state.get("current_lang", "en")
speech_lang = "en-US" if lang == "en" else "zh-CN"
st.title(f"Nội dung AI đã tạo {'🇬🇧' if lang == 'en' else '🇨🇳'}")
st.caption("Hội thoại và bài nghe AI đã sinh — xem lại bất cứ lúc nào.")

kind = st.selectbox("Loại nội dung", {"listening": "🎧 Bài nghe", "dialogue": "💬 Hội thoại", "speaking": "🎤 Đề nói VSTEP"})

try:
    items = database.list_lessons(lang, kind=kind)
except Exception as e:
    st.error(str(e))
    st.stop()

if not items:
    st.info("Chưa có nội dung nào. Vào trang Luyện nói hoặc Luyện nghe để tạo.")

for it in items:
    with st.container(border=True):
        st.markdown(f"**{it['title'] or '(không có tên)'}**")
        st.caption(it["created_at"][:16])
        if st.button("👁 Xem", key=f"view{it['id']}"):
            st.session_state["view_lesson"] = it["id"]
        if st.button("🗑 Xoá", key=f"del{it['id']}"):
            database.delete_lesson(it["id"])
            st.rerun()

lesson_id = st.session_state.get("view_lesson")
if lesson_id:
    d = database.get_lesson(lesson_id)
    if d:
        payload = d["payload"] or {}
        st.markdown("---")
        st.subheader(d["title"])

        if d["kind"] == "listening":
            for line in payload.get("transcript", []):
                st.markdown(f"**{line.get('speaker','A')}:** {line.get('en','')}")
                if line.get("pinyin"):
                    st.markdown(f"<span class='pinyin'>{line['pinyin']}</span>", unsafe_allow_html=True)
                if line.get("vi"):
                    st.caption(line["vi"])
            st.markdown("##### Câu hỏi")
            for i, q in enumerate(payload.get("questions", []), 1):
                st.markdown(f"{i}. {q.get('question','')}")
                for o in q.get("options", []):
                    mark = "✅" if o["key"] == q.get("answer") else "  "
                    st.caption(f"{mark} {o['key']}. {o['text']}")
                if q.get("explain"):
                    st.caption(f"💡 {q['explain']}")

        elif d["kind"] == "dialogue":
            for line in payload.get("lines", []):
                st.markdown(f"**{line.get('speaker','A')}:** {line.get('en','')}")
                if line.get("pinyin"):
                    st.markdown(f"<span class='pinyin'>{line['pinyin']}</span>", unsafe_allow_html=True)
                if line.get("vi"):
                    st.caption(line["vi"])
                if line.get("tip"):
                    st.caption(f"💡 {line['tip']}")

        elif d["kind"] == "speaking":
            if payload.get("prompt_text"):
                st.markdown(payload["prompt_text"])
            for q in payload.get("questions", []):
                st.markdown(f"**{q.get('en','')}**")
                if q.get("vi"):
                    st.caption(q["vi"])
            for o in payload.get("options", []):
                st.markdown(f"**{o.get('key')}.** {o.get('text','')}")
            for i, idea in enumerate(payload.get("ideas", []), 1):
                st.markdown(f"{i}. {idea.get('en','')}")
            if payload.get("sample_answer"):
                st.markdown("##### Bài nói mẫu")
                st.markdown(payload["sample_answer"])
