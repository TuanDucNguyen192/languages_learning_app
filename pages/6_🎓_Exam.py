import streamlit as st

import ai
import db as database
from speech import tts_html

st.title("Thi thử VSTEP 🎓")
st.caption("AI sinh đề theo cấu trúc VSTEP bậc 3-5. Chấm Nghe + Đọc tự động; Viết chấm bằng AI.")

tab_gen, tab_list = st.tabs(["✨ Tạo đề", "📋 Đã tạo"])

with tab_gen:
    c1, c2 = st.columns(2)
    mode = c1.selectbox("Loại đề", {"mini": "⚡ Rút gọn (nhanh)", "full": "🎯 Đầy đủ (35+40 câu)"})
    level = c2.selectbox("Trình độ", ["B1", "B2", "C1"])
    topics = database.list_topics("en")
    topic_opts = {"Không giới hạn": None}
    for t in topics:
        topic_opts[f"{t.get('icon','📘')} {t['name_vi']}"] = t["id"]
    sel = st.selectbox("Chủ đề", list(topic_opts.keys()))

    if st.button("✨ Tạo đề thi", type="primary"):
        try:
            with st.spinner("AI đang soạn đề (Nghe → Đọc → Viết → Nói)… có thể mất 1-3 phút"):
                vocab = database.list_words("en", topic_id=topic_opts[sel], q="")[:25]
                vocab_lines = "\n".join(f"- {w['term']}" for w in vocab) or "(không có)"
                theme = sel if sel != "Không giới hạn" else "đời sống, học tập, môi trường"
                base = f"Trình độ: {level}\nChủ đề: {theme}\nTừ vựng nên dùng:\n{vocab_lines}"

                q_count = 8 if mode == "mini" else 12

                # Nghe
                listen = ai.chat_json(
                    [
                        {"role": "system", "content": 'Bạn là chuyên gia ra đề VSTEP phần NGHE. Chỉ trả JSON: {"title":"...","transcript":[{"speaker":"A|B","en":"...","vi":"..."}],"questions":[{"id":1,"question":"...","options":[{"key":"A","text":"..."},{"key":"B","text":"..."},{"key":"C","text":"..."},{"key":"D","text":"..."}],"answer":"A","explain":"..."}]} transcript 12-18 câu tiếng Anh có bản dịch.'},
                        {"role": "user", "content": f"{base}\n\nSố câu hỏi: {q_count}"},
                    ],
                    max_tokens=6000,
                )

                st.spinner("Đang soạn phần Đọc…")
                # Doc
                reading = ai.chat_json(
                    [
                        {"role": "system", "content": 'Bạn là chuyên gia ra đề VSTEP phần ĐỌC. Chỉ trả JSON: {"title":"...","text":"bài đọc 250-350 từ","vi":"bản dịch","questions":[giống trên]}'},
                        {"role": "user", "content": f"{base}\n\nSố câu hỏi: {q_count}"},
                    ],
                    max_tokens=6000,
                )

                # Viet
                writing = ai.chat_json(
                    [
                        {"role": "system", "content": 'Bạn ra đề VSTEP phần VIẾT. Chỉ trả JSON: {"tasks":[{"task_no":1,"kind":"letter","prompt_text":"...","prompt_vi":"...","instructions":["..."],"min_words":100,"max_words":140},{"task_no":2,"kind":"essay","prompt_text":"...","prompt_vi":"...","instructions":["..."],"min_words":220,"max_words":280}]}'},
                        {"role": "user", "content": base},
                    ],
                    max_tokens=3000,
                )

                # Noi
                speaking = ai.chat_json(
                    [
                        {"role": "system", "content": 'Bạn ra đề VSTEP phần NÓI. Chỉ trả JSON: {"parts":[{"part_no":1,"title":"Tương tác xã hội","prompt_text":"...","prompt_vi":"...","questions":[{"en":"...","vi":"...","hint":"..."}]},{"part_no":2,"title":"Thảo luận giải pháp","prompt_text":"...","prompt_vi":"...","situation":"...","options":[{"key":"A","text":"...","vi":"..."},{"key":"B","text":"...","vi":"..."},{"key":"C","text":"...","vi":"..."}]},{"part_no":3,"title":"Phát triển chủ đề","prompt_text":"...","prompt_vi":"...","ideas":[{"en":"...","vi":"..."}]}]}'},
                        {"role": "user", "content": base},
                    ],
                    max_tokens=3500,
                )

                paper = {
                    "label": "VSTEP bậc 3-5",
                    "level": level,
                    "mode": mode,
                    "listening": {"parts": [listen], "minutes": 40},
                    "reading": {"passages": [reading], "minutes": 60},
                    "writing": {"tasks": writing.get("tasks", []), "minutes": 60},
                    "speaking": {"parts": speaking.get("parts", []), "minutes": 12},
                }
                title = f"VSTEP {level} · {theme[:40]}"
                paper_id = database.save_exam_paper(title, level, mode, paper)
                st.session_state["exam_paper"] = {"id": paper_id, "title": title, "payload": paper}
                st.success(f"Đã tạo đề #{paper_id}")
                st.rerun()
        except Exception as e:
            st.error(str(e))

    paper = st.session_state.get("exam_paper")
    if paper:
        p = paper["payload"]
        st.markdown("---")
        st.subheader(paper["title"])

        # ----- Nghe -----
        st.markdown("### 🎧 Nghe")
        for part in p["listening"]["parts"]:
            st.markdown(f"**{part.get('title','Phần 1')}**")
            tts_html(
                " ".join(l["en"] for l in part.get("transcript", [])),
                lang="en-US", rate=0.92, autoplay=False, height=40,
            )
            for l in part.get("transcript", []):
                st.caption(f"{l.get('speaker','A')}: {l['en']}")
            for i, q in enumerate(part.get("questions", []), 1):
                st.markdown(f"**{i}. {q['question']}**")
                picked = st.radio(
                    f"q_{paper['id']}_{q['id']}",
                    [o["key"] for o in q["options"]],
                    format_func=lambda k, q=q: f"{k}. {next(o['text'] for o in q['options'] if o['key']==k)}",
                    horizontal=True,
                    label_visibility="collapsed",
                )
                st.session_state.setdefault("exam_answers", {})[q["id"]] = picked

        # ----- Doc -----
        st.markdown("### 📖 Đọc")
        for ps in p["reading"]["passages"]:
            st.markdown(f"**{ps.get('title','Bài 1')}**")
            st.markdown(ps.get("text", ""))
            with st.expander("Xem bản dịch"):
                st.markdown(ps.get("vi", ""))
            for i, q in enumerate(ps.get("questions", []), 1):
                st.markdown(f"**{i}. {q['question']}**")
                picked = st.radio(
                    f"q_{paper['id']}_{q['id']}",
                    [o["key"] for o in q["options"]],
                    format_func=lambda k, q=q: f"{k}. {next(o['text'] for o in q['options'] if o['key']==k)}",
                    horizontal=True,
                    label_visibility="collapsed",
                )
                st.session_state.setdefault("exam_answers", {})[q["id"]] = picked

        # ----- Nop bai -----
        if st.button("📤 Nộp bài & chấm", type="primary"):
            answers = st.session_state.get("exam_answers", {})
            all_q = {}
            for part in p["listening"]["parts"]:
                for q in part.get("questions", []):
                    all_q[q["id"]] = q
            for ps in p["reading"]["passages"]:
                for q in ps.get("questions", []):
                    all_q[q["id"]] = q

            correct = sum(1 for qid, q in all_q.items() if answers.get(qid) == q.get("answer"))
            st.metric("Số câu đúng", f"{correct}/{len(all_q)}")

            detail = []
            for qid, q in all_q.items():
                picked = answers.get(qid)
                ok = picked == q.get("answer")
                detail.append((qid, ok, q))
                st.markdown(f"{'✅' if ok else '❌'} {q['question']}")
                if not ok:
                    st.caption(f"Đáp án: {q['answer']} · {q.get('explain','')}")

            try:
                database.save_exam_attempt(
                    {
                        "paper_id": paper["id"],
                        "answers": answers,
                        "listening_raw": correct,
                        "listening_max": len(all_q),
                    }
                )
            except Exception:
                pass

with tab_list:
    papers = database.list_exam_papers()
    if not papers:
        st.info("Chưa có đề nào.")
    for p in papers:
        with st.container(border=True):
            st.markdown(f"**#{p['id']}** {p['title']} · {p['level']} · {p['mode']}")
