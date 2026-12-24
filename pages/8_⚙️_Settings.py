import streamlit as st

import ai
import db as database

st.title("Cài đặt ⚙️")

st.subheader("🗄️ Supabase")
result = database.test_connection()
st.markdown(result)
st.caption(
    "URL + key cấu hình trong `.env` (local) hoặc Streamlit secrets (cloud). "
    "Dùng SUPABASE_SERVICE_KEY cho app cá nhân; ANON_KEY chỉ nên dùng khi đã bật RLS."
)

st.subheader("🤖 DeepSeek")
key = database.deepseek_api_key()
if key:
    st.markdown(f"✅ Đã cấu hình key (`{key[:6]}…{key[-4:]}`) · model: `{database.deepseek_model()}`")
else:
    st.error("❌ Chưa có DEEPSEEK_API_KEY")
if st.button("🔌 Kiểm tra kết nối DeepSeek"):
    try:
        r = ai.chat([{"role": "user", "content": "Reply with exactly: OK"}], max_tokens=10)
        st.success(f"Kết nối OK — phản hồi: {r}")
    except Exception as e:
        st.error(str(e))

st.subheader("ℹ️ Thông tin")
st.markdown(
    """
- **Lưu trữ**: Supabase Postgres (cloud) — schema trong `supabase/schema.sql`
- **Chạy local**: `.venv\\Scripts\\python.exe -m streamlit run app.py`
- **Deploy**: đẩy folder này lên GitHub → Streamlit Cloud → cấu hình secrets
- Xem chi tiết: `README-streamlit.md`
"""
)
