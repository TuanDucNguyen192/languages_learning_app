import re

import streamlit as st

import db as database
from speech import tts_html
from ui import lang_switch

lang = lang_switch()
speech_lang = "en-US" if lang == "en" else "zh-CN"
st.title(f"Nghe – viết {'🇬🇧' if lang == 'en' else '🇨🇳'}")
st.caption("Nghe phát âm rồi viết lại. Đúng → hiện ví dụ; sai → so sánh từng từ.")

st.session_state.setdefault("dict_items", None)
st.session_state.setdefault("dict_idx", 0)
st.session_state.setdefault("dict_last_id", None)

# ---- Chọn kho từ vựng (chủ đề / phần học) ----
topics = database.list_topics(lang)
topic_opts = {"Tất cả chủ đề": None}
for t in topics:
    topic_opts[f"{t.get('icon','📘')} {t['name_vi']}"] = t["id"]

decks = database.list_decks(lang)
deck_opts = {"Tất cả các phần": None}
for d in decks:
    deck_opts[f"{d['title']} ({d['word_count']} từ)"] = d["id"]

c_t, c_d = st.columns(2)
sel_topic = c_t.selectbox("Chủ đề", list(topic_opts.keys()), key="dict_topic")
sel_deck = c_d.selectbox("Phần học", list(deck_opts.keys()), key="dict_deck")
sel_topic_id = topic_opts[sel_topic]
sel_deck_id = deck_opts[sel_deck]

MODE_OPTS = {"mixed": "Trộn (từ + câu)", "word": "Chỉ từ", "sentence": "Chỉ câu"}

c1, c2, c3 = st.columns(3)
dmode = c1.selectbox("Chế độ", list(MODE_OPTS.keys()), format_func=MODE_OPTS.get, key="dict_mode")
speed = c2.slider("Tốc độ đọc", 0.5, 1.2, 0.8 if lang == "zh" else 0.9, 0.05, key="dict_speed")
if c3.button("▶️ Bắt đầu / bài mới", type="primary", use_container_width=True, key="dict_start"):
    try:
        items = database.get_queue(
            lang,
            deck_id=sel_deck_id,
            topic_id=sel_topic_id,
            mode=dmode,
            direction="en_vi",
            limit=10,
        )
        if dmode == "sentence":
            items = [x for x in items if (x.get("words") or {}).get("example_en")]
        st.session_state.dict_items = items
        st.session_state.dict_idx = 0
        st.session_state.dict_last_id = None
        st.session_state["dict_scope"] = sel_deck
        if not items:
            st.warning("Không có thẻ nào trong phạm vi này. Thử chọn phạm vi rộng hơn.")
    except Exception as e:
        st.error(f"Lỗi tải bài: {e}")

# Đổi phạm vi / chế độ → bỏ phiên cũ
if st.session_state.get("dict_scope") not in (None, sel_deck):
    st.session_state.dict_items = None
    st.session_state.dict_scope = sel_deck

items = st.session_state.dict_items
if not items:
    st.info("Chọn phạm vi rồi bấm **▶️ Bắt đầu**.")
    st.stop()

if st.session_state.dict_idx >= len(items):
    st.success("🎉 Hoàn thành phiên chép chính tả!")
    st.session_state.dict_items = None
    st.stop()

card = items[st.session_state.dict_idx]
w = card.get("words") or {}
is_sentence = card.get("mode") == "sentence" and w.get("example_en")
target = w["example_en"] if is_sentence else w.get("term", "")

st.markdown(f"**{st.session_state.dict_idx + 1}/{len(items)}** · {'Câu' if is_sentence else 'Từ'}")
if w.get("meaning_vi"):
    st.caption(f"Nghĩa gợi ý: {w['meaning_vi']}")
if w.get("pos"):
    st.caption(w["pos"])


def compare(typed: str, target: str, lang: str):
    is_zh = lang == "zh"
    if is_zh:
        norm = lambda s: [c for c in re.sub(r"[，。？！、；：\s.,!?;:'\"]", "", s or "")]
        a, b = norm(typed), norm(target)
    else:
        norm = lambda s: [x for x in re.sub(r"[^\w\s'-]", " ", (s or "").lower()).split() if x]
        a, b = norm(typed), norm(target)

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


# ---- TTS: tự phát khi sang câu mới; nút Nghe lại dùng cờ speak-once ----
if st.session_state.dict_last_id != card["id"]:
    tts_html(target, lang=speech_lang, rate=speed, autoplay=True, height=1)
    st.session_state.dict_last_id = card["id"]

if st.button("🔊 Nghe lại", key="dict_replay"):
    st.session_state["dict_speak_once"] = target

# ---- Nhập & kiểm tra ----
typed = st.text_input(
    "Viết lại những gì bạn nghe được",
    key=f"inp_{st.session_state.dict_idx}",
    placeholder="…" if lang != "zh" else "在这里写…",
)

c1, c2 = st.columns(2)
check = c1.button("✅ Kiểm tra", type="primary", use_container_width=True, key=f"chk_{st.session_state.dict_idx}")
give_up = c2.button("👁 Xem đáp án", use_container_width=True, key=f"give_{st.session_state.dict_idx}")

if give_up:
    st.markdown(f"**Đáp án:** {target}")
    st.markdown(f"**Nghĩa:** {w.get('meaning_vi') or '—'}")
    if w.get("pinyin"):
        st.markdown(f"<span class='pinyin'>{w['pinyin']}</span>", unsafe_allow_html=True)
    if st.button("Tiếp theo →", key=f"next_give_{st.session_state.dict_idx}"):
        st.session_state.dict_idx += 1
        st.rerun()

if check and (typed or "").strip():
    tokens, score = compare(typed, target, lang)
    try:
        database.save_dictation_log(w["id"], card.get("mode", "word"), typed, score >= 90, score)
    except Exception:
        pass

    if score >= 90:
        st.success(f"✅ Chính xác! ({score}%)")
        st.markdown(f"**Đáp án:** {target}")
        if w.get("example_en") and not is_sentence:
            st.info(f"📖 Ví dụ: {w['example_en']}")
            if w.get("example_vi"):
                st.caption(w["example_vi"])
        if w.get("collocation"):
            st.caption(f"🔗 Cụm từ: {w['collocation']}")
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

    if st.button("Tiếp theo →", type="primary", key=f"next_{st.session_state.dict_idx}"):
        st.session_state.dict_idx += 1
        st.rerun()

# Phát lại 1 lần nếu có cờ (đặt ở cuối để component render sau khi UI vẽ xong)
if st.session_state.pop("dict_speak_once", None):
    tts_html(target, lang=speech_lang, rate=max(0.45, speed - 0.2), autoplay=True, height=1)
