import streamlit as st

import ai
import db as database
from speech import tts_html

lang = st.session_state.get("current_lang", "en")
speech_lang = "en-US" if lang == "en" else "zh-CN"
st.title(f"Luyện nghe {'🎵' if lang == 'en' else '🎵'}")
st.caption("AI soạn bài nghe từ kho từ vựng của bạn — nghe rồi trả lời trắc nghiệm.")

st.session_state.setdefault("listen_lesson", None)
st.session_state.setdefault("listen_answers", {})
st.session_state.setdefault("listen_submitted", False)

# ---------------------------- Tao bai moi ----------------------------

topics = database.list_topics(lang)
topic_opts = {"Tất cả chủ đề": None}
for t in topics:
    topic_opts[f"{t.get('icon','📘')} {t['name_vi']}"] = t["id"]

c1, c2 = st.columns([2, 1])
sel_topic = c1.selectbox("Chủ đề", list(topic_opts.keys()))
level = c2.selectbox(
    "Trình độ",
    ["A1", "A2", "B1", "B2", "C1"] if lang == "en" else [f"HSK{i}" for i in range(1, 7)],
    index=1,
    key="listen_level",
)

if st.button("✨ Tạo bài nghe bằng AI", type="primary"):
    try:
        with st.spinner("AI đang soạn bài nghe…"):
            vocab = database.list_words(lang, topic_id=topic_opts[sel_topic], q="")[:15]
            vocab_lines = "\n".join(
                f"- {w['term']}" + (f" [{w['pinyin']}]" if w.get("pinyin") else "")
                for w in vocab
            ) or "(không có — dùng từ vựng phổ biến)"
            topic_name = sel_topic if sel_topic != "Tất cả chủ đề" else "đời sống hằng ngày"

            if lang == "en":
                sys_p = (
                    'Bạn là giáo viên tiếng Anh soạn bài nghe VSTEP cho người Việt. Chỉ trả JSON: '
                    '{"title":"...","transcript":[{"speaker":"A|B","en":"...","vi":"..."}],'
                    '"questions":[{"id":1,"question":"...","options":[{"key":"A","text":"..."},'
                    '{"key":"B","text":"..."},{"key":"C","text":"..."}],"answer":"A","explain":"tiếng Việt"}]} '
                    "transcript 10-14 câu tiếng Anh tự nhiên có bản dịch; câu hỏi bám sát nội dung."
                )
            else:
                sys_p = (
                    'Bạn là giáo viên tiếng Trung soạn bài nghe HSK cho người Việt. Chỉ trả JSON: '
                    '{"title":"...","transcript":[{"speaker":"A|B","en":"chữ Hán","pinyin":"...","vi":"..."}],'
                    '"questions":[{"id":1,"question":"...","options":[{"key":"A","text":"..."},'
                    '{"key":"B","text":"..."},{"key":"C","text":"..."}],"answer":"A","explain":"tiếng Việt"}]} '
                    "transcript 8-12 câu chữ Hán giản thể kèm pinyin và bản dịch."
                )

            data = ai.chat_json(
                [
                    {"role": "system", "content": sys_p},
                    {"role": "user", "content": f"Chủ đề: {topic_name}\nTrình độ: {level}\n\nTừ vựng nên dùng:\n{vocab_lines}"},
                ],
                max_tokens=6000,
            )

            payload = {
                "title": data.get("title", "Bài nghe"),
                "transcript": data.get("transcript", []),
                "questions": data.get("questions", []),
                "level": level,
            }
            if not payload["transcript"]:
                st.error("AI không trả về nội dung bài nghe. Thử lại.")
                st.stop()
            lesson_id = database.save_lesson("listening", payload["title"], payload, lang)
            st.session_state.listen_lesson = {"id": lesson_id, **payload}
            st.session_state.listen_answers = {}
            st.session_state.listen_submitted = False
            st.session_state.listen_last_id = None
            st.rerun()
    except Exception as e:
        st.error(f"Lỗi tạo bài nghe: {e}")

lesson = st.session_state.listen_lesson
if not lesson:
    st.info("Chọn chủ đề rồi bấm **Tạo bài nghe bằng AI** — bài sẽ được lưu để luyện lại.")
    st.stop()

# ---------------------------- Hoc bai nghe ----------------------------

st.markdown("---")
st.subheader(lesson["title"])
st.caption(f"Trình độ {lesson.get('level','')} · {len(lesson['transcript'])} câu · {len(lesson['questions'])} câu hỏi")

c1, c2, c3 = st.columns(3)
if c1.button("▶️ Nghe cả bài"):
    st.session_state["listen_speak_once"] = " ".join(
        l.get("en", "") for l in lesson["transcript"]
    )
if c2.button("👁 Bật/tắt lời thoại"):
    st.session_state["listen_show_text"] = not st.session_state.get("listen_show_text", False)
if c3.button("🔁 Làm lại"):
    st.session_state.listen_answers = {}
    st.session_state.listen_submitted = False

st.markdown("#### Bài nghe")
for i, line in enumerate(lesson["transcript"]):
    who = "👤 B" if line.get("speaker") == "B" else "🧑 A"
    b1, b2 = st.columns([0.08, 3])
    if b1.button("🔊", key=f"spk_{i}"):
        st.session_state["listen_speak_once"] = line.get("en", "")
    with b2:
        if st.session_state.get("listen_show_text"):
            st.markdown(f"**{who}** {line.get('en','')}")
            if line.get("pinyin"):
                st.markdown(f"<span class='pinyin'>{line['pinyin']}</span>", unsafe_allow_html=True)
            if line.get("vi"):
                st.caption(line["vi"])
        else:
            n = max(12, min(48, len(line.get("en", ""))))
            st.caption(f"{who} {'•' * n}  *(bấm 🔊 để nghe)*")

st.markdown("#### Câu hỏi")
questions = lesson.get("questions", [])
answers = st.session_state.listen_answers
submitted = st.session_state.listen_submitted

correct = 0
for qi, q in enumerate(questions, 1):
    opts = q.get("options", [])
    if not opts:
        continue
    picked = st.radio(
        f"{qi}. {q.get('question','')}",
        [o["key"] for o in opts],
        format_func=lambda k, q=q: f"{k}. {next((o['text'] for o in q['options'] if o['key'] == k), '')}",
        horizontal=True,
        key=f"lq_{lesson['id']}_{q.get('id', qi)}",
        disabled=submitted,
    )
    answers[str(q.get("id", qi))] = picked
    if submitted:
        ok = picked == q.get("answer")
        if ok:
            correct += 1
        st.markdown(f"{'✅' if ok else '❌'} Đáp án đúng: **{q.get('answer')}**")
        if q.get("explain") and not ok:
            st.caption(f"💡 {q['explain']}")

if not submitted and st.button("📤 Nộp bài", type="primary"):
    st.session_state.listen_submitted = True
    st.rerun()

if submitted:
    pct = round(correct / max(1, len(questions)) * 100)
    if pct >= 80:
        st.success(f"🎉 {correct}/{len(questions)} đúng ({pct}%) — rất tốt!")
    elif pct >= 50:
        st.warning(f"💪 {correct}/{len(questions)} đúng ({pct}%) — bật lời thoại nghe lại nhé")
    else:
        st.error(f"🔁 {correct}/{len(questions)} đúng ({pct}%) — nghe từng câu (bấm 🔊) rồi làm lại")

# ---------------------------- Cac bai da tao ----------------------------

st.markdown("---")
st.markdown("#### 📜 Bài nghe đã tạo")
try:
    past = database.list_lessons(lang, kind="listening", limit=15)
except Exception as e:
    past = []
    st.caption(f"(Không tải được lịch sử: {e})")
for p in past:
    if st.button(f"📄 {p['title']}", key=f"open_lsn_{p['id']}"):
        d = database.get_lesson(p["id"])
        if d and d.get("payload"):
            st.session_state.listen_lesson = {"id": d["id"], **d["payload"]}
            st.session_state.listen_answers = {}
            st.session_state.listen_submitted = False
            st.rerun()

# ---------------------------- TTS slot ----------------------------

speak_text = st.session_state.pop("listen_speak_once", None)
if speak_text:
    tts_html(speak_text, lang=speech_lang, rate=0.85, autoplay=True, height=1)
