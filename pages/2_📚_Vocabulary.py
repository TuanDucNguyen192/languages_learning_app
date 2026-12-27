import csv
import io
import re
import unicodedata

import streamlit as st

import db as database

lang = st.session_state.get("current_lang", "en")
st.title(f"Kho từ vựng {'🇬🇧' if lang == 'en' else '🇨🇳'}")

try:
    topics = database.list_topics(lang)
    words = database.list_words(lang)
    all_decks = database.list_decks(lang)
except Exception as e:
    st.error(f"Lỗi Supabase: {e}")
    st.info("Chạy `.venv\\Scripts\\python.exe verify_supabase.py` để kiểm tra cấu hình.")
    st.stop()

tab_view, tab_import, tab_manage = st.tabs(["📋 Kho từ vựng", "📥 Nhập từ vựng", "🗂️ Chủ đề & phần học"])

# ============================ TAB 1: XEM ============================

with tab_view:
    topic_opts = {"Tất cả chủ đề": None}
    for t in topics:
        topic_opts[f"{t.get('icon','📘')} {t['name_vi']}"] = t["id"]

    c1, c2 = st.columns([2, 1])
    selected_topic = c1.selectbox("Chủ đề", list(topic_opts.keys()))
    search = c2.text_input("Tìm từ", "")

    topic_id = topic_opts[selected_topic]
    shown = [
        w for w in words
        if (topic_id is None or w["deck_id"] == topic_id)
        and (not search or search.lower() in (w["term"] or "").lower()
             or search.lower() in (w.get("meaning_vi") or "").lower())
    ]
    st.caption(f"{len(shown)} từ")

    if not shown:
        st.info("Không có từ nào trong phạm vi này. Dùng tab **📥 Nhập từ vựng** để thêm.")
    for w in shown:
        with st.container(border=True):
            col1, col2, col3 = st.columns([0.9, 2.4, 1.2])
            with col1:
                st.markdown(f"**{w['term']}**")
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
                if b1.button("✏️", key=f"edit{w['id']}"):
                    st.session_state[f"editing_{w['id']}"] = not st.session_state.get(f"editing_{w['id']}", False)
                    st.rerun()
                if b2.button("🗑️", key=f"del{w['id']}"):
                    database.delete_word(w["id"])
                    st.cache_data.clear()
                    st.rerun()

            if st.session_state.get(f"editing_{w['id']}"):
                with st.form(f"edit_form_{w['id']}"):
                    st.markdown(f"**Sửa: {w['term']}**")
                    e1, e2 = st.columns(2)
                    new_term = e1.text_input("Từ", value=w["term"], key=f"t{w['id']}")
                    new_phon = e2.text_input(
                        "Pinyin" if lang == "zh" else "IPA",
                        value=(w.get("pinyin") if lang == "zh" else w.get("phonetic")) or "",
                        key=f"p{w['id']}",
                    )
                    new_pos = e1.text_input("Từ loại", value=w.get("pos") or "", key=f"po{w['id']}")
                    levels = ["A1","A2","B1","B2","C1","C2"] if lang == "en" else [f"HSK{i}" for i in range(1, 7)]
                    cur_level = w.get("level") or (levels[1] if lang == "en" else levels[1])
                    new_level = e2.selectbox("Trình độ", levels, index=levels.index(cur_level) if cur_level in levels else 1, key=f"lv{w['id']}")
                    new_vi = st.text_input("Nghĩa tiếng Việt", value=w.get("meaning_vi") or "", key=f"mv{w['id']}")
                    new_ex_en = st.text_input("Câu ví dụ", value=w.get("example_en") or "", key=f"ee{w['id']}")
                    new_ex_vi = st.text_input("Dịch ví dụ", value=w.get("example_vi") or "", key=f"ev{w['id']}")
                    new_coll = st.text_input("Cụm từ thường đi kèm", value=w.get("collocation") or "", key=f"co{w['id']}")

                    deck_opts = {d["title"]: d["id"] for d in all_decks} or {"(chưa có phần)": w["deck_id"]}
                    cur_deck = next((k for k, v in deck_opts.items() if v == w["deck_id"]), list(deck_opts)[0])
                    new_deck_title = st.selectbox("Phần học", list(deck_opts.keys()), key=f"dk{w['id']}",
                                                  index=list(deck_opts).index(cur_deck) if cur_deck in deck_opts else 0)

                    s1, s2 = st.columns(2)
                    if s1.form_submit_button("💾 Lưu", type="primary"):
                        try:
                            payload = {
                                "term": new_term, "pos": new_pos, "meaning_vi": new_vi,
                                "example_en": new_ex_en, "example_vi": new_ex_vi,
                                "collocation": new_coll, "level": new_level,
                                "deck_id": deck_opts[new_deck_title],
                            }
                            if lang == "zh":
                                payload["pinyin"] = new_phon
                            else:
                                payload["phonetic"] = new_phon
                            database.update_word(w["id"], payload)
                            st.session_state[f"editing_{w['id']}"] = False
                            st.cache_data.clear()
                            st.rerun()
                        except Exception as e:
                            st.error(f"Lỗi: {e}")
                    if s2.form_submit_button("Huỷ"):
                        st.session_state[f"editing_{w['id']}"] = False
                        st.rerun()

# ============================ TAB 2: NHAP ============================

SAMPLE_EN = (
    "term,phonetic,pos,meaning_vi,example_en,example_vi,collocation,level\n"
    "procrastinate,/prəˈkræstɪneɪt/,v,trì hoãn,Stop procrastinating and start now.,Đừng trì hoãn nữa.,put off until tomorrow,B1\n"
    "resilient,/rɪˈzɪliənt/,adj,kiên cường,She is resilient after setbacks.,Cô ấy kiên cường sau thất bại.,resilient to change,B2"
)
SAMPLE_ZH = (
    "term,pinyin,pos,meaning_vi,example_en,example_vi,collocation,level\n"
    "起床,qǐ chuáng,v,thức dậy,我每天七点起床。,Tôi thức dậy lúc 7 giờ.,早上起床,HSK1\n"
    "吃饭,chī fàn,v,ăn cơm,你吃饭了吗？,Bạn ăn cơm chưa?,请吃饭,HSK1"
)


def _norm_header(s: str) -> str:
    s = unicodedata.normalize("NFD", str(s or ""))
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = s.replace("đ", "d").replace("Đ", "D")
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


FIELD_ALIASES = {
    "term": ["term", "word", "tu", "vocab", "english", "en", "tu vung", "hanzi", "chinese", "zh", "tu khoa", "headword"],
    "phonetic": ["phonetic", "ipa", "phat am", "cach doc"],
    "pinyin": ["pinyin", "pin yin", "phien am", "han viet"],
    "pos": ["pos", "part of speech", "type", "loai tu", "word type", "tu loai"],
    "meaning_vi": ["meaning vi", "vi", "nghia", "vietnamese", "tieng viet", "nghia tieng viet", "nghia tu", "nghia"],
    "meaning_en": ["meaning en", "definition", "def", "dinh nghia", "en meaning"],
    "example_en": ["example en", "example", "vi du", "example sentence", "sentence", "cau vi du", "例句"],
    "example_vi": ["example vi", "vi du vi", "dich", "example translation", "dich cau", "ban dich"],
    "collocation": ["collocation", "collocations", "collocate", "phrase", "phrases", "cum tu", "cum tu thuong di kem", "cum tu thuong gap", "cum tu co dinh", "word partnership", "ket hop tu", "cach dung"],
    "level": ["level", "trinh do", "cefr", "band", "hsk", "cap do"],
    "notes": ["notes", "note", "ghi chu", "tip", "tips", "luu y"],
}


def map_header(h: str):
    raw = _norm_header(h)
    if not raw:
        return None
    best = {"score": 0, "target": None, "length": 0}
    for target, aliases in FIELD_ALIASES.items():
        for alias in aliases:
            a = _norm_header(alias)
            if not a:
                continue
            score = 0
            if raw == a:
                score = 100
            elif raw.startswith(a + " ") or raw.endswith(" " + a) or raw == a:
                score = 70
            elif len(a) >= 5 and (f" {a} " in f" {raw} " or a in raw):
                score = 40
            if score and (score > best["score"] or (score == best["score"] and len(a) > best["length"])):
                best = {"score": score, "target": target, "length": len(a)}
    return best["target"]


def parse_csv_text(text: str):
    text = text.replace("\ufeff", "").strip()
    if not text:
        return [], [], []
    first_line = text.split("\n", 1)[0]
    delim = ","
    for d in (";", "\t", "|"):
        if first_line.count(d) > first_line.count(","):
            delim = d
            break
    rows = list(csv.reader(io.StringIO(text), delimiter=delim))
    rows = [r for r in rows if any(c.strip() for c in r)]
    if not rows:
        return [], [], []
    header = [h.strip() for h in rows[0]]
    mapped = [map_header(h) for h in header]
    items = []
    for r in rows[1:]:
        obj = {}
        for i, m in enumerate(mapped):
            if m and i < len(r):
                obj[m] = r[i].strip()
        if obj.get("term"):
            items.append(obj)
    return header, mapped, items


with tab_import:
    if not all_decks:
        st.warning("Chưa có phần học nào. Hãy sang tab **🗂️ Chủ đề & phần học** để tạo trước.")
        st.stop()

    deck_opts = {f"{d['title']} ({d['word_count']} từ)": d["id"] for d in all_decks}
    sel_deck = st.selectbox("Nhập vào phần học", list(deck_opts.keys()), key="import_deck")
    deck_id = deck_opts[sel_deck]

    st.caption(
        "Định dạng: dòng đầu là tên cột, mỗi dòng sau là 1 từ. Phân tách bằng dấu phẩy `,`, "
        "chấm phẩy `;` hoặc tab. Tên cột tiếng Việt cũng được (vd: `Từ`, `Nghĩa tiếng Việt`, "
        "`Cụm từ thường đi kèm`, `Trình độ`)."
    )

    c_up, c_fill = st.columns(2)
    uploaded = c_up.file_uploader("📁 Chọn file .csv / .txt / .tsv", type=["csv", "txt", "tsv"])
    if c_fill.button(f"📋 Điền mẫu {'ZH' if lang == 'zh' else 'EN'}"):
        st.session_state["import_text"] = SAMPLE_ZH if lang == "zh" else SAMPLE_EN
        st.rerun()

    if uploaded is not None:
        try:
            st.session_state["import_text"] = uploaded.read().decode("utf-8-sig", errors="replace")
            st.caption(f"Đã nạp file: {uploaded.name}")
        except Exception as e:
            st.error(f"Không đọc được file: {e}")

    csv_text = st.text_area(
        "Dán dữ liệu CSV",
        key="import_text",
        height=200,
        placeholder=(SAMPLE_ZH if lang == "zh" else SAMPLE_EN),
    )

    if st.button("👁 Xem trước", disabled=not (csv_text or "").strip(), key="do_preview"):
        st.session_state["show_import_preview"] = True

    if st.session_state.get("show_import_preview") and (csv_text or "").strip():
        header, mapped, items = parse_csv_text(csv_text)
        if not items:
            st.error("Không đọc được dòng dữ liệu nào. Dòng đầu phải là tên cột.")
        else:
            st.success(f"Đọc được **{len(items)} từ**")
            unmapped = [h for h, m in zip(header, mapped) if m is None]
            if unmapped:
                st.warning(f"Cột không nhận diện: {', '.join(unmapped)} — sẽ bỏ qua")
            st.dataframe(
                [{k: v for k, v in it.items()} for it in items[:25]],
                use_container_width=True,
                hide_index=True,
            )
            if len(items) > 25:
                st.caption(f"…và {len(items) - 25} dòng nữa")

            if st.button(f"📥 Nhập {len(items)} từ", type="primary", key="do_import"):
                try:
                    with st.spinner("Đang nhập…"):
                        inserted, skipped = database.bulk_create_words(deck_id, items)
                    st.cache_data.clear()
                    st.success(f"✅ Đã nhập {inserted} từ, bỏ qua {skipped} từ trùng/trống.")
                    st.session_state["show_import_preview"] = False
                    st.session_state["import_text"] = ""
                except Exception as e:
                    st.error(f"Lỗi nhập: {e}")

# ============================ TAB 3: QUAN LY ============================

# ============================ TAB 3: QUAN LY ============================

with tab_manage:
    st.markdown("### ➕ Tạo chủ đề")
    t1, t2 = st.columns(2)
    name_vi = t1.text_input("Tên chủ đề (VI)", key="nt_vi")
    name_en = t2.text_input("Tên chủ đề (EN)", key="nt_en")
    i1, i2 = st.columns(2)
    icon = i1.text_input("Biểu tượng", value="📘", max_chars=4, key="nt_icon")
    color = i2.color_picker("Màu", "#3b82f6", key="nt_color")
    if st.button("Tạo chủ đề", key="create_topic", type="primary"):
        if name_vi and name_en:
            database.create_topic(lang, name_vi, name_en, icon, color, "")
            st.cache_data.clear()
            st.success("Đã tạo chủ đề")
            st.rerun()
        else:
            st.error("Nhập đủ tên VI + EN")

    st.markdown("### ➕ Tạo phần học")
    if not topics:
        st.info("Tạo chủ đề trước.")
    else:
        tt = st.selectbox("Thuộc chủ đề", [t["name_vi"] for t in topics], key="nd_topic")
        d1, d2 = st.columns(2)
        dt = d1.text_input("Tên phần học", key="nd_title")
        levels = ["A1","A2","B1","B2","C1","C2"] if lang == "en" else [f"HSK{i}" for i in range(1, 7)]
        lv = d2.selectbox("Trình độ", levels, index=1, key="nd_level")
        if st.button("Tạo phần học", key="create_deck", type="primary"):
            if tt and dt:
                tid = next(t["id"] for t in topics if t["name_vi"] == tt)
                database.create_deck(tid, dt, lv)
                st.cache_data.clear()
                st.success("Đã tạo phần học")
                st.rerun()
            else:
                st.error("Chọn chủ đề và nhập tên phần")

    st.divider()
    st.markdown("### 🗑️ Xoá thư mục")
    st.caption("⚠️ Xoá chủ đề sẽ xoá toàn bộ phần học + từ vựng + tiến độ bên trong. Không hoàn tác.")
    topic_opts2 = {"— chọn —": None}
    for t in topics:
        topic_opts2[f"{t.get('icon','📘')} {t['name_vi']}"] = t["id"]
    to_del = st.selectbox("Xoá chủ đề", list(topic_opts2.keys()), key="del_topic")
    if topic_opts2[to_del] and st.button("🗑️ Xoá chủ đề này", type="primary", key="do_del_topic"):
        database.delete_topic(topic_opts2[to_del])
        st.cache_data.clear()
        st.success("Đã xoá")
        st.rerun()

    deck_opts3 = {"— chọn —": None}
    for d in all_decks:
        deck_opts3[f"{d['title']} ({d['word_count']} từ)"] = d["id"]
    to_del_d = st.selectbox("Xoá phần học", list(deck_opts3.keys()), key="del_deck")
    if deck_opts3[to_del_d] and st.button("🗑️ Xoá phần học này", type="primary", key="do_del_deck"):
        database.delete_deck(deck_opts3[to_del_d])
        st.cache_data.clear()
        st.success("Đã xoá")
        st.rerun()
