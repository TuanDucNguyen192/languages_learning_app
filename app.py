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

    database.get_client()
    _conn = database.test_connection()
except Exception as e:
    st.error(f"⚠️ Chưa kết nối được Supabase: {e}")
    st.info(
        "Kiểm tra `.env` (SUPABASE_URL, SUPABASE_SERVICE_KEY) hoặc Streamlit secrets. "
        "Xem hướng dẫn trong README-streamlit.md."
    )
    st.stop()

pages = {
    "📊 Tổng quan": "pages/1_📊_Dashboard.py",
    "📚 Kho từ vựng": "pages/2_📚_Vocabulary.py",
    "🎯 Học thẻ": "pages/3_🎯_Study.py",
    "🎧 Nghe – viết": "pages/4_🎧_Dictation.py",
    "✍️ Luyện viết": "pages/5_✍️_Writing.py",
    "🎓 Thi thử VSTEP": "pages/6_🎓_Exam.py",
    "🗂️ Nội dung AI": "pages/7_🗂️_Saved.py",
    "⚙️ Cài đặt": "pages/8_⚙️_Settings.py",
}

pg = st.navigation([st.Page(p, title=k) for k, p in pages.items()])
with st.sidebar:
    st.markdown("### 🌏 Ngôn ngữ học")
    _lang = st.radio(
        "Ngôn ngữ",
        options=["en", "zh"],
        format_func=lambda c: "🇬🇧 Tiếng Anh" if c == "en" else "🇨🇳 Tiếng Trung",
        label_visibility="collapsed",
        key="current_lang",
    )
    st.markdown("---")
    st.caption("Language Tutor · Streamlit + Supabase")
pg.run()
