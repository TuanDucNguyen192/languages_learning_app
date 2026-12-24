import streamlit as st

import db as database

lang = st.session_state.get("current_lang", "en")
st.title(f"Kho từ vựng {'🇬🇧' if lang == 'en' else '🇨🇳'}")

# ---------- Bo loc ----------
try:
    topics = database.list_topics(lang)
except Exception as e:
    st.error(str(e))
    st.stop()

topic_opts = {"Tất cả chủ đề": None}
for t in topics:
    topic_opts[f"{t.get('icon','📘')} {t['name_vi']}"] = t["id"]

c1, c2 = st.columns([2, 1])
selected_topic = c1.selectbox("Chủ đề", list(topic_opts.keys()))
search = c2.text_input("Tìm từ", "")

topic_id = topic_opts[selected_topic]
try:
    decks = database.list_decks(lang, topic_id)
    words = database.list_words(lang, topic_id=topic_id, q=search)
except Exception as e:
    st.error(str(e))
    st.stop()

if not words:
    st.info("Không có từ nào trong phạm vi này.")
    st.stop()

# ---------- Bang tu ----------
st.caption(f"{len(words)} từ")
for w in words:
    with st.container(border=True):
        col1, col2, col3 = st.columns([0.9, 2.4, 1.2])
        with col1:
            display = w["term"]
            st.markdown(f"**{display}**", unsafe_allow_html=True)
            if lang == "zh" and w.get("pinyin"):
                st.markdown(f"<span class='pinyin'>{w['pinyin']}</span>", unsafe_allow_html=True)
            if w.get("phonetic"):
                st.caption(w["phonetic"])
            if w.get("pos"):
                st.caption(w["pos"])
        with col2:
            st.write(w.get("meaning_vi") or "—")
            if w.get("example_en"):
                st.caption(f"💬 {w['example_en']}")
                if w.get("example_vi"):
                    st.caption(w["example_vi"])
            if w.get("collocation"):
                st.caption(f"🔗 {w['collocation']}")
        with col3:
            st.caption(f"Trình độ: {w.get('level') or '—'}")
            st.caption(f"Phần: {w.get('deck_title') or '—'}")
            b1, b2 = st.columns(2)
            if b1.button("✏️", key=f"edit{w['id']}", help="Sửa"):
                st.session_state[f"editing_{w['id']}"] = True
            if b2.button("🗑️", key=f"del{w['id']}", help="Xoá"):
                database.delete_word(w["id"])
                st.cache_data.clear()
                st.rerun()

        # Form sua inline
        if st.session_state.get(f"editing_{w['id']}"):
            with st.form(f"edit_form_{w['id']}"):
                st.markdown(f"**Sửa: {w['term']}**")
                e1, e2 = st.columns(2)
                new_term = e1.text_input("Từ", value=w["term"], key=f"t{w['id']}")
                if lang == "zh":
                    new_phon = e2.text_input("Pinyin", value=w.get("pinyin") or "", key=f"p{w['id']}")
                else:
                    new_phon = e2.text_input("IPA", value=w.get("phonetic") or "", key=f"p{w['id']}")
                new_pos = e1.text_input("Từ loại", value=w.get("pos") or "", key=f"po{w['id']}")
                new_level = e2.selectbox("Trình độ", ["A1","A2","B1","B2","C1","C2"] if lang=="en" else [f"HSK{i}" for i in range(1,7)],
                                         index=(["A1","A2","B1","B2","C1","C2"] if lang=="en" else [f"HSK{i}" for i in range(1,7)]).index(w.get("level") or ("A2" if lang=="en" else "HSK2")),
                                         key=f"lv{w['id']}")
                new_vi = st.text_input("Nghĩa tiếng Việt", value=w.get("meaning_vi") or "", key=f"mv{w['id']}")
                new_ex_en = st.text_input("Câu ví dụ", value=w.get("example_en") or "", key=f"ee{w['id']}")
                new_ex_vi = st.text_input("Dịch ví dụ", value=w.get("example_vi") or "", key=f"ev{w['id']}")
                new_coll = st.text_input("Cụm từ thường đi kèm", value=w.get("collocation") or "", key=f"co{w['id']}")

                deck_opts = {d["title"]: d["id"] for d in decks} or {"(chưa có phần)": None}
                cur_deck = next((k for k, v in deck_opts.items() if v == w["deck_id"]), list(deck_opts)[0])
                new_deck = st.selectbox("Phần học", list(deck_opts.keys()), key=f"dk{w['id']}", index=list(deck_opts).index(cur_deck) if cur_deck in deck_opts else 0)

                s1, s2 = st.columns(2)
                if s1.form_submit_button("💾 Lưu", type="primary"):
                    try:
                        payload = {
                            "term": new_term, "pos": new_pos, "meaning_vi": new_vi,
                            "example_en": new_ex_en, "example_vi": new_ex_vi,
                            "collocation": new_coll, "level": new_level, "deck_id": deck_opts[new_deck],
                        }
                        if lang == "zh":
                            payload["pinyin"] = new_phon
                        else:
                            payload["phonetic"] = new_phon
                        database.update_word(w["id"], payload)
                        st.session_state[f"editing_{w['id']}"] = False
                        st.cache_data.clear()
                        st.success("Đã lưu")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Lỗi: {e}")
                if s2.form_submit_button("Huỷ"):
                    st.session_state[f"editing_{w['id']}"] = False
                    st.rerun()

st.divider()

# ---------- Them tu moi ----------
with st.expander("➕ Thêm từ mới"):
    with st.form("add_word"):
        decks_all = database.list_decks(lang)
        if not decks_all:
            st.warning("Chưa có phần học nào. Hãy thêm chủ đề và phần học trước.")
            st.stop()
        a1, a2 = st.columns(2)
        deck = a1.selectbox("Phần học", [d["title"] for d in decks_all])
        term = a1.text_input(f"Từ {'(chữ Hán)' if lang == 'zh' else 'tiếng Anh'}")
        phon = a2.text_input("Pinyin" if lang == "zh" else "IPA")
        pos = a2.text_input("Từ loại")
        mvi = st.text_input("Nghĩa tiếng Việt")
        c1, c2 = st.columns(2)
        ex_en = c1.text_input("Câu ví dụ")
        ex_vi = c2.text_input("Dịch ví dụ")
        coll = c1.text_input("Cụm từ thường đi kèm")
        if st.form_submit_button("Thêm từ", type="primary"):
            if not term:
                st.error("Nhập từ vựng")
            else:
                try:
                    deck_id = next(d["id"] for d in decks_all if d["title"] == deck)
                    payload = {"term": term, "pos": pos, "meaning_vi": mvi, "example_en": ex_en,
                               "example_vi": ex_vi, "collocation": coll}
                    if lang == "zh":
                        payload["pinyin"] = phon
                    else:
                        payload["phonetic"] = phon
                    database.create_word(deck_id, payload)
                    st.cache_data.clear()
                    st.success("Đã thêm từ")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))

with st.expander("➕ Thêm chủ đề / phần học"):
    t1, t2 = st.columns(2)
    name_vi = t1.text_input("Tên chủ đề (VI)", key="nt_vi")
    name_en = t2.text_input("Tên chủ đề (EN)", key="nt_en")
    i1, i2 = st.columns(2)
    icon = i1.text_input("Biểu tượng", value="📘", max_chars=4)
    color = i1.color_picker("Màu", "#3b82f6")
    if st.button("Tạo chủ đề", key="create_topic"):
        if name_vi and name_en:
            database.create_topic(lang, name_vi, name_en, icon, color, "")
            st.cache_data.clear()
            st.success("Đã tạo chủ đề")
            st.rerun()
        else:
            st.error("Nhập đủ tên VI + EN")

    st.markdown("---")
    st.caption("Thêm phần học")
    tt = st.selectbox("Thuộc chủ đề", [f"{t['name_vi']}" for t in topics], key="new_deck_topic")
    dt = st.text_input("Tên phần học", key="new_deck_title")
    lv = st.selectbox("Trình độ", ["A1","A2","B1","B2","C1","C2"] if lang=="en" else [f"HSK{i}" for i in range(1,7)], key="new_deck_level")
    if st.button("Tạo phần học", key="create_deck"):
        if tt and dt:
            tid = next(t["id"] for t in topics if t["name_vi"] == tt)
            database.create_deck(tid, dt, lv)
            st.cache_data.clear()
            st.success("Đã tạo phần học")
            st.rerun()
        else:
            st.error("Chọn chủ đề và nhập tên phần")

st.markdown("---")
st.markdown("### 🗑️ Xoá thư mục")
topic_opts2 = {"— chọn chủ đề —": None}
for t in topics:
    topic_opts2[f"{t.get('icon','📘')} {t['name_vi']}"] = t["id"]
to_del = st.selectbox("Chọn chủ đề để xoá (xoá cả phần + từ bên trong!)", list(topic_opts2.keys()))
if topic_opts2[to_del]:
    if st.button("🗑️ Xoá chủ đề này", type="primary"):
        database.delete_topic(topic_opts2[to_del])
        st.cache_data.clear()
        st.success("Đã xoá")
        st.rerun()

deck_opts3 = {"— chọn phần để xoá —": None}
for d in decks:
    deck_opts3[f"{d['title']} ({d['word_count']} từ)"] = d["id"]
to_del_d = st.selectbox("Hoặc xoá một phần học", list(deck_opts3.keys()))
if deck_opts3[to_del_d]:
    if st.button("🗑️ Xoá phần học này", type="primary"):
        database.delete_deck(deck_opts3[to_del_d])
        st.cache_data.clear()
        st.success("Đã xoá")
        st.rerun()
