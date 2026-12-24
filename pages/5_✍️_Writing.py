import streamlit as st

import ai
import db as database

lang = st.session_state.get("current_lang", "en")
st.title(f"Luyện viết {'🇬🇧' if lang == 'en' else '🇨🇳'}")
st.caption("AI ra đề từ kho từ vựng của bạn, chấm theo rubric và sửa từng lỗi.")

tab_gen, tab_hist = st.tabs(["✍️ Luyện viết", "📜 Bài đã viết"])

with tab_gen:
    topics = database.list_topics(lang)
    topic_opts = {"Tất cả chủ đề": None}
    for t in topics:
        topic_opts[f"{t.get('icon','📘')} {t['name_vi']}"] = t["id"]

    c1, c2 = st.columns(2)
    sel_topic = c1.selectbox("Lấy từ vựng từ", list(topic_opts.keys()))
    if lang == "en":
        exam = c2.selectbox("Form đề", {"vstep": "VSTEP (Task 1 thư / Task 2 luận)", "general": "Tự do"})
    else:
        exam = c2.selectbox("Form đề", {"hsk": "HSK (đoạn văn / thư)", "general": "Tự do"})
    level = st.selectbox("Trình độ", ["A1","A2","B1","B2","C1"] if lang=="en" else [f"HSK{i}" for i in range(1,7)],
                         index=2 if lang=="en" else 1)
    extra = st.text_input("Yêu cầu thêm (tuỳ chọn)", placeholder="VD: viết email xin nghỉ phép")

    if st.button("✨ Tạo đề bằng AI", type="primary"):
        try:
            with st.spinner("AI đang ra đề từ vốn từ của bạn…"):
                vocab = database.list_words(lang, topic_id=topic_opts[sel_topic], q="")
                vocab = vocab[:20]
                vocab_lines = "\n".join(
                    f"- {w['term']}" + (f" [{w['pinyin']}]" if w.get("pinyin") else "") + (f" ({w['pos']})" if w.get("pos") else "")
                    for w in vocab
                ) or "(không có)"

                if lang == "en":
                    sys_prompt = f"""Bạn là giám khảo VSTEP ra đề viết cho người Việt.
Chỉ trả về JSON: {{"tasks":[{{"task_no":1,"kind":"letter","prompt_text":"...","prompt_vi":"...","instructions":["..."],"min_words":100,"max_words":140}},{{"task_no":2,"kind":"essay","prompt_text":"...","prompt_vi":"...","instructions":["..."],"min_words":220,"max_words":280}}]}}
Task 1: thư/email 100-140 từ. Task 2: bài luận 220-280 từ. prompt_vi mô tả bằng tiếng Việt.
{f"Form: {exam}" if exam == "general" else ""}"""
                else:
                    sys_prompt = f"""Bạn là giáo viên tiếng Trung ra đề viết HSK cho người Việt.
Chỉ trả về JSON: {{"tasks":[{{"task_no":1,"kind":"paragraph","prompt_text":"...","prompt_vi":"...","instructions":["..."],"min_words":80,"max_words":150}}]}}
prompt_text là chữ Hán giản thể; prompt_vi mô tả tiếng Việt."""

                data = ai.chat_json(
                    [
                        {"role": "system", "content": sys_prompt},
                        {
                            "role": "user",
                            "content": f"Trình độ: {level}\nChủ đề: {sel_topic}\n{extra}\n\nTừ vựng nên dùng:\n{vocab_lines}",
                        },
                    ],
                    max_tokens=3000,
                )
                tasks = data.get("tasks", [])
                if not tasks:
                    st.error("AI không trả về đề bài. Thử lại.")
                    st.stop()

                for t in tasks:
                    task_id = database.save_writing_task(
                        {
                            "lang": lang,
                            "kind": t.get("kind", "essay"),
                            "exam": exam,
                            "task_no": t.get("task_no", 1),
                            "title": t.get("prompt_vi", "Đề viết")[:120],
                            "prompt_vi": t.get("prompt_vi", ""),
                            "prompt_text": t.get("prompt_text", ""),
                            "requirements": t.get("instructions", []),
                            "min_words": t.get("min_words", 100),
                            "max_words": t.get("max_words", 250),
                            "difficulty": level,
                        }
                    )
                    st.session_state[f"writing_task_{i}"] = {
                        "id": task_id,
                        **t,
                    }
                st.rerun()
        except Exception as e:
            st.error(str(e))

    # Hien de bai da sinh trong phien
    for i in range(3):
        task = st.session_state.get(f"writing_task_{i}")
        if not task:
            continue
        with st.container(border=True):
            st.markdown(f"### Task {task['task_no']} · {task.get('kind','')}")
            st.markdown(task.get("prompt_text", ""))
            if task.get("prompt_vi"):
                st.caption(task["prompt_vi"])
            for r in task.get("instructions", []):
                st.caption(f"• {r}")

            text = st.text_area("Bài viết của bạn", height=220, key=f"draft_{i}")
            words = len(text.split()) if text.strip() else 0
            st.caption(f"{words} từ (yêu cầu {task.get('min_words')}–{task.get('max_words')})")

            if st.button("🤖 Nộp bài & chấm", key=f"grade_{i}", type="primary", disabled=not text.strip()):
                try:
                    with st.spinner("AI đang chấm theo rubric…"):
                        sys_p = """Bạn là giám khảo VSTEP/HSK chấm bài viết người Việt. Chỉ trả JSON:
{"score":0-100,"band":"...","criteria":{"task_fulfillment":0-100,"organization":0-100,"vocabulary":0-100,"grammar":0-100},"errors":[{"original":"...","fixed":"...","type":"...","explain":"tiếng Việt"}],"strengths":["..."],"improvements":["..."],"corrected":"bài đã sửa","comment":"nhận xét tiếng Việt"}"""
                        res = ai.chat_json(
                            [
                                {"role": "system", "content": sys_p},
                                {
                                    "role": "user",
                                    "content": f"Đề: {task.get('prompt_text')}\nBài viết:\n{text}",
                                },
                            ],
                            max_tokens=4000,
                        )
                        database.save_writing_submission(
                            {
                                "task_id": task["id"],
                                "lang": lang,
                                "content": text,
                                "word_count": words,
                                "score": res.get("score", 0),
                                "band": res.get("band", ""),
                                "criteria": res.get("criteria", {}),
                                "errors": res.get("errors", []),
                                "strengths": res.get("strengths", []),
                                "improvements": res.get("improvements", []),
                                "corrected": res.get("corrected", ""),
                            }
                        )
                    st.success(f"Điểm: {res.get('score')} · Xếp loại: {res.get('band')}")
                    crit = res.get("criteria", {})
                    c1, c2, c3, c4 = st.columns(4)
                    for col, (k, label) in zip(
                        (c1, c2, c3, c4),
                        [
                            ("task_fulfillment", "Hoàn thành đề"),
                            ("organization", "Mạch lạc"),
                            ("vocabulary", "Từ vựng"),
                            ("grammar", "Ngữ pháp"),
                        ],
                    ):
                        col.metric(label, crit.get(k, 0))
                    if res.get("comment"):
                        st.info(res["comment"])
                    if res.get("errors"):
                        st.markdown("**Lỗi cụ thể:**")
                        for e in res["errors"]:
                            st.markdown(f"- ~~{e['original']}~~ → **{e['fixed']}**")
                            if e.get("explain"):
                                st.caption(e["explain"])
                    if res.get("corrected"):
                        st.markdown("**Bài đã sửa:**")
                        st.markdown(res["corrected"])
                except Exception as ex:
                    st.error(str(ex))

with tab_hist:
    subs = database.list_writing_submissions(lang)
    if not subs:
        st.info("Chưa có bài nào.")
    for s in subs[:20]:
        with st.container(border=True):
            st.markdown(f"**{s.get('band') or ''} {s.get('score','—')} điểm** · {s.get('word_count', 0)} từ")
            st.caption(s.get("content", "")[:200] + ("…" if len(s.get("content", "")) > 200 else ""))
