import streamlit as st

import db as database
from speech import tts_html

lang = st.session_state.get("current_lang", "en")
speech_lang = "en-US" if lang == "en" else "zh-CN"
st.title(f"Nghe – viết {'🇬🇧' if lang == 'en' else '🇨🇳'}")
st.caption("Nghe phát âm rồi viết lại. Đúng → hiện ví dụ; sai → so sánh từng từ.")

if "dict_items" not in st.session_state or st.session_state.get("dict_lang") != lang:
    st.session_state.dict_items = None
    st.session_state.dict_idx = 0
    st.session_state.dict_lang = lang

c1, c2, c3, c4 = st.columns(4)
dmode = c1.selectbox("Chế độ", {"mixed": "Trộn", "word": "Chỉ từ", "sentence": "Chỉ câu"})
speed = c2.slider("Tốc độ đọc", 0.5, 1.2, 0.8 if lang == "zh" else 0.9, 0.05)
if c4.button("▶️ Bắt đầu / bài mới", type="primary"):
    try:
        st.session_state.dict_items = database.get_queue(
            lang, mode=dmode, direction="en_vi", limit=10
        )
        # Bo nhung tu khong co cau vi du khi che do cau
        if dmode == "sentence":
            st.session_state.dict_items = [x for x in st.session_state.dict_items if x["words"].get("example_en")]
        st.session_state.dict_idx = 0
    except Exception as e:
        st.error(str(e))

items = st.session_state.dict_items
if not items:
    st.info("Chọn phạm vi rồi bấm **Bắt đầu**.")
    st.stop()

if st.session_state.dict_idx >= len(items):
    st.success("🎉 Hoàn thành phiên chép chính tả!")
    st.session_state.dict_items = None
    st.stop()

card = items[st.session_state.dict_idx]
w = card["words"]
is_sentence = card["mode"] == "sentence" and w.get("example_en")
target = w["example_en"] if is_sentence else w["term"]


def compare(typed: str, target: str, lang: str):
    is_zh = lang == "zh"
    if is_zh:
        import re

        norm = lambda s: [c for c in re.sub(r"[，。？！、；：\s.,!?;:'\"]", "", s or "")]
        a, b = norm(typed), norm(target)
    else:
        import re

        norm = lambda s: [
            x for x in re.sub(r"[^\w\s'-]", " ", (s or "").lower()).split() if x
        ]
        a, b = norm(typed), norm(target)

    # LCS
    n, m = len(a), len(b)
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            dp[i][j] = dp[i - 1][j - 1] + 1 if a[i - 1] == b[j - 1] else max(dp[i - 1][j], dp[i][j - 1])

    tokens = []
    i, j = n, m
    while i > 0 and j > 0:
        if a[i - 1] == b[j - 1]:
            tokens.append(("ok", b[j - 1]))
            i -= 1
            j -= 1
        elif dp[i - 1][j] >= dp[i][j - 1]:
            tokens.append(("extra", a[i - 1]))
            i -= 1
        else:
            tokens.append(("missing", b[j - 1]))
            j -= 1
    while i > 0:
        tokens.append(("extra", a[i - 1]))
        i -= 1
    while j > 0:
        tokens.append(("missing", b[j - 1]))
        j -= 1
    tokens.reverse()
    ok_count = sum(1 for s, _ in tokens if s == "ok")
    score = round(ok_count / len(b) * 100) if b else 0
    return tokens, score


st.markdown(f"**{st.session_state.dict_idx + 1}/{len(items)}** · {'Câu' if is_sentence else 'Từ'}")
if w.get("meaning_vi"):
    st.caption(f"Nghĩa gợi ý: {w['meaning_vi']}")
if w.get("pos"):
    st.caption(w["pos"])

tts_html(target, lang=speech_lang, rate=speed, autoplay=True, height=1)

typed = st.text_input(
    "Viết lại những gì bạn nghe được",
    value="",
    key=f"inp_{st.session_state.dict_idx}",
    placeholder="…" if lang != "zh" else "在这里写…",
)

c1, c2 = st.columns(2)
check = c1.button("✅ Kiểm tra", type="primary", use_container_width=True)
give_up = c2.button("👁 Xem đáp án", use_container_width=True)

if give_up:
    st.markdown(f"**Đáp án:** {target}")
    st.markdown(f"**Nghĩa:** {w.get('meaning_vi') or '—'}")
    if w.get("pinyin"):
        st.markdown(f"<span class='pinyin'>{w['pinyin']}</span>", unsafe_allow_html=True)
    if st.button("Tiếp theo →"):
        st.session_state.dict_idx += 1
        st.rerun()

if check and typed.strip():
    tokens, score = compare(typed, target, lang)
    if score >= 90:
        st.success(f"✅ Chính xác! ({score}%)")
        st.markdown(f"**Đáp án:** {target}")
        if w.get("example_en"):
            st.info(f"📖 Ví dụ: {w['example_en']}")
            if w.get("example_vi"):
                st.caption(w["example_vi"])
        if w.get("collocation"):
            st.caption(f"🔗 Cụm từ: {w['collocation']}")
        try:
            database.save_dictation_log(w["id"], card["mode"], typed, True, score)
        except Exception:
            pass
    else:
        st.error(f"❌ Chưa đúng ({score}%)")
        st.markdown(f"**Bạn viết:** {typed}")
        st.markdown(f"**Đáp án:** {target}")
        st.markdown("**So sánh từng từ:**")
        html_tokens = " ".join(
            f"<span class='badge {'badge-green' if s == 'ok' else ('badge-red' if s == 'extra' else 'badge-warn')}'>{t}</span>"
            for s, t in tokens
        )
        st.markdown(html_tokens, unsafe_allow_html=True)
        try:
            database.save_dictation_log(w["id"], card["mode"], typed, False, score)
        except Exception:
            pass

    if st.button("Tiếp theo →", type="primary"):
        st.session_state.dict_idx += 1
        st.rerun()
