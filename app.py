"""
Language Tutor — Streamlit + Supabase
Chay: .venv\\Scripts\\python.exe -m streamlit run app.py
"""
import streamlit as st

st.set_page_config(
    page_title="Language Tutor",
    page_icon="🇬🇧",
    layout="wide",
    initial_sidebar_state="expanded",
)

# CSS giong ban Node
st.markdown(
    """
<style>
  .stApp { background: radial-gradient(1200px 600px at 10% -10%, #16243d 0%, #0b1220 55%) fixed; color: #e8eefb; }
  h1, h2, h3, h4, span, p, div, label, li, td, th { color: #e8eefb !important; }
  .muted { color: #8ea0bf !important; }
  .stButton > button { border-radius: 10px; font-weight: 600; border: 1px solid #26334d; background: #1c2841; color: #e8eefb; }
  .stButton > button[kind="primary"] { background: linear-gradient(135deg,#3b82f6,#2563eb); border: none; }
  .stTextInput input, .stTextArea textarea, .stSelectbox > div > div {
      background: #0e1626 !important; color: #e8eefb !important; border: 1px solid #26334d !important; border-radius: 10px;
  }
  .stTextArea textarea { line-height: 1.7; }
  div[data-testid="stMetric"] { background: linear-gradient(180deg,#151f33,#111a2b); border: 1px solid #26334d; border-radius: 14px; padding: 16px; }
  div[data-testid="stMetricValue"] { color: #fff !important; }
  div[data-testid="stMetricLabel"] p { color: #8ea0bf !important; }
  .stDataFrame { background: transparent; }
  section[data-testid="stSidebar"] { background: #111a2b; border-right: 1px solid #26334d; }
  .hanzi { font-size: 26px; letter-spacing: 2px; font-weight: 600; }
  .pinyin { color: #fbbf24; font-size: 13px; }
  .badge { display:inline-block; padding:3px 10px; border-radius:20px; background:rgba(79,140,255,.13);
           border:1px solid rgba(79,140,255,.28); color:#b9d0ff; font-size:12px; font-weight:600; }
  .badge-green { background:rgba(34,197,94,.13); border-color:rgba(34,197,94,.3); color:#86efac; }
  .badge-red { background:rgba(239,68,68,.13); border-color:rgba(239,68,68,.3); color:#fca5a5; }
  .badge-warn { background:rgba(245,158,11,.13); border-color:rgba(245,158,11,.3); color:#fcd34d; }
  .stTabs [data-basweb="tab-list"] { gap: 6px; }
</style>
""",
    unsafe_allow_html=True,
)

# Kiem tra cau hinh som de bao loi ro rang
try:
    import db as database

    _conn = database.test_connection()
except Exception as e:
    st.error(f"⚠️ Chưa kết nối được Supabase: {e}")

    # ---- Panel chan doan ----
    st.subheader("Chẩn đoán cấu hình")
    status = database.config_status()

    st.markdown("### 1. Trạng thái các key")
    for name in ("SUPABASE_URL", "SUPABASE_SERVICE_KEY", "DEEPSEEK_API_KEY", "DEEPSEEK_MODEL"):
        s = status[name]
        if not s["found"]:
            st.markdown(f"- ❌ `{name}` — **chưa có**", unsafe_allow_html=True)
        elif s.get("placeholder"):
            st.markdown(f"- ⚠️ `{name}` — **vẫn là giá trị mẫu**, cần thay bằng giá trị thật", unsafe_allow_html=True)
        else:
            alias_note = f" (dùng tên thay thế `{s['alias']}`)" if s.get("alias") else ""
            st.markdown(
                f"- ✅ `{name}` — đã có{alias_note} (nguồn: {s['source']}) `{s['preview']}`",
                unsafe_allow_html=True,
            )

    seen = status.get("_secrets_keys") or []
    if seen:
        st.markdown(f"### 2. Streamlit secrets đang chứa: `{', '.join(seen)}`")
        st.caption(
            "Các tên sau đây đều được chấp nhận: `SUPABASE_KEY` = key Supabase; "
            "`AI_API_KEY` / `AI_BASE_URL` / `AI_MODEL` = DeepSeek."
        )
    else:
        st.markdown("### 2. Streamlit secrets: **TRỐNG**")
        st.warning(
            "App không thấy secrets nào. Nếu bạn đã dán rồi, hãy kiểm tra đã bấm **Save** chưa, "
            "và dán vào đúng app (mỗi app có ô Secrets riêng)."
        )

    st.markdown("### 3. Cách sửa (2 phút)")
    st.markdown(
        """
**A. Trên Streamlit Cloud (web):**

1. Mở app → góc dưới phải bấm **⋯ Manage app** → **Settings** → **Secrets**
2. Dán khối này rồi bấm **Save** (app tự reboot):

```toml
SUPABASE_URL = "https://xxxxx.supabase.co"
SUPABASE_KEY = "key-supabase-của-bạn"
AI_API_KEY = "key-deepseek-của-bạn"
AI_BASE_URL = "https://api-sf1.deploy.com/api/v1"
AI_MODEL = "deepseek-ai/deepseek-v4.1-flash-1017"
```

Các tên dưới đây đều được app chấp nhận (bộ nào cũng được, miễn đủ 4 nhóm):

| Nhóm | Tên chuẩn | Tên thay thế được chấp nhận |
|---|---|---|
| URL Supabase | `SUPABASE_URL` | — |
| Key Supabase | `SUPABASE_SERVICE_KEY` | `SUPABASE_KEY`, `SUPABASE_ANON_KEY` |
| Key AI | `DEEPSEEK_API_KEY` | `AI_API_KEY` |
| Địa chỉ AI | `DEEPSEEK_BASE_URL` | `AI_BASE_URL` |
| Model AI | `DEEPSEEK_MODEL` | `AI_MODEL` |

> ⚠️ Nếu bạn dùng **DeepSeek qua proxy** (key không bắt đầu bằng `sk-`) thì bắt buộc phải có dòng
> `DEEPSEEK_BASE_URL = "https://proxy-cua-ban/v1"` — nếu thiếu, app sẽ gọi thẳng api.deepseek.com
> và báo lỗi 401. Xem đúng giá trị trong file `.env` local của bạn.
>
> ⚠️ Key Supabase bắt đầu `sb_publishable_...` **chỉ dùng được khi bảng chưa bật RLS** (như schema
> hiện tại). Muốn an toàn hơn, lấy key `service_role` tại Project Settings → API → `service_role`.

**B. Local:** điền vào file `.env` trong thư mục `streamlit-app` rồi chạy lại.

**Lấy giá trị:** Supabase Dashboard → **Project Settings → API** → `Project URL` và key
`service_role`. Lấy DeepSeek tại platform.deepseek.com/api_keys (bắt đầu bằng `sk-`).
"""
    )

    if st.button("🔄 Kiểm tra lại kết nối"):
        st.cache_data.clear()
        st.rerun()
    st.stop()

pages = {
    "📊 Tổng quan": "pages/1_📊_Dashboard.py",
    "📚 Kho từ vựng": "pages/2_📚_Vocabulary.py",
    "🎯 Học thẻ": "pages/3_🎯_Study.py",
    "🎧 Nghe – viết": "pages/4_🎧_Dictation.py",
    "🎵 Luyện nghe": "pages/4_🎧_Listening.py",
    "✍️ Luyện viết": "pages/5_✍️_Writing.py",
    "🎓 Thi thử VSTEP": "pages/6_🎓_Exam.py",
    "🗂️ Nội dung AI": "pages/7_🗂️_Saved.py",
    "⚙️ Cài đặt": "pages/8_⚙️_Settings.py",
}

pg = st.navigation([st.Page(p, title=k) for k, p in pages.items()])
with st.sidebar:
    st.markdown("### 🌏 Ngôn ngữ học")
    # Radio sidebar có key riêng ('sidebar_lang') — không xung đột với nút trên trang
    st.session_state["sidebar_lang"] = st.session_state.get("current_lang", "en")
    _lang = st.radio(
        "Ngôn ngữ",
        options=["en", "zh"],
        format_func=lambda c: "🇬🇧 Tiếng Anh" if c == "en" else "🇨🇳 Tiếng Trung",
        label_visibility="collapsed",
        key="sidebar_lang",
    )
    if _lang != st.session_state.get("current_lang", "en"):
        st.session_state["current_lang"] = _lang
        st.rerun()
    st.markdown("---")
    st.caption("Language Tutor · Streamlit + Supabase")
pg.run()
