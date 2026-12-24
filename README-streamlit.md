# Language Tutor — bản Streamlit + Supabase

Bản web host của Language Tutor: chạy trên **Streamlit**, lưu dữ liệu trên **Supabase Postgres**.

> Bản này là **bản rút gọn** của app Node local, gồm: Kho từ vựng (CRUD + xoá thư mục),
> Học thẻ SRS, Nghe–viết, Luyện viết (AI ra đề + chấm), Thi thử VSTEP, Nội dung AI.
> Luyện **nói bằng micro** không có trong bản này (Streamlit không hỗ trợ Web Speech API
> cho nhận dạng giọng nói) — phần Nói trong đề thi chỉ xem đề + bài mẫu.

---

## 1. Chuẩn bị Supabase

1. Tạo project tại <https://supabase.com> (bản free đủ dùng).
2. Vào **SQL Editor** → **New query** → dán nội dung file `supabase/schema.sql` → **Run**.
3. Vào **Project Settings → API**, lấy:
   - `Project URL` → `SUPABASE_URL`
   - `service_role` key → `SUPABASE_SERVICE_KEY`

> Dùng `service_role` vì app cá nhân, không cần RLS. Nếu muốn public app cho nhiều người,
> phải bật RLS + viết policies và đổi sang `anon` key — nói với mình nếu cần.

## 2. Cấu hình

```powershell
cd english-tutor\streamlit-app
copy .env.example .env
notepad .env
```

Điền: `SUPABASE_URL`, `SUPABASE_SERVICE_KEY`, `DEEPSEEK_API_KEY` (key DeepSeek cũ đang dùng).

## 3. Chuyển dữ liệu cũ sang Supabase

```powershell
.venv\Scripts\python.exe migrate_sqlite_to_supabase.py
```

Script đọc `english-tutor/data/english-tutor.db` và chuyển hết: chủ đề, phần, từ, tiến độ SRS,
lịch sử ôn, bài viết, đề thi, nội dung AI. File âm thanh (`data/audio/`) cần tải lên Storage thủ công
(nếu có).

## 4. Chạy local

```powershell
Run Streamlit.bat
```

Hoặc thủ công:

```powershell
.venv\Scripts\python.exe -m streamlit run app.py
```

Trình duyệt mở `http://localhost:8501`.

## 5. Deploy lên web (Streamlit Cloud) — miễn phí

1. Đẩy folder `streamlit-app/` lên GitHub (kèm `requirements.txt`, **không kèm `.venv` và `.env`**).
2. Vào <https://share.streamlit.io> → **New app** → chọn repo/folder.
3. **Advanced settings → Secrets**, dán:

```toml
SUPABASE_URL = "https://xxxxx.supabase.co"
SUPABASE_SERVICE_KEY = "eyJ..."
DEEPSEEK_API_KEY = "sk-..."
DEEPSEEK_MODEL = "deepseek-chat"
```

4. Deploy. App chạy tại `https://tên-app.streamlit.app`.

> App đọc cấu hình từ cả `.env` lẫn Streamlit secrets — code tự ưu tiên secrets trên cloud.

---

## Chức năng bản Streamlit

| Trang | Nội dung |
|---|---|
| 📊 Tổng quan | Số thẻ đến hạn, từ đã thuộc, tiến độ |
| 📚 Kho từ vựng | Xem/sửa/xoá từng từ, thêm từ, thêm chủ đề/phần, xoá thư mục |
| 🎯 Học thẻ | Flashcard SRS SM-2, TTS đọc, chấm 4 mức |
| 🎧 Nghe – viết | Nghe rồi viết lại từ/câu, so sánh từng từ |
| ✍️ Luyện viết | AI ra đề từ kho từ vựng, chấm rubric, sửa lỗi |
| 🎓 Thi thử VSTEP | Sinh đề 4 kỹ năng, chấm Nghe/Đọc tự động, Viết chấm AI |
| 🗂️ Nội dung AI | Xem lại hội thoại/bài nghe AI đã sinh |

## Khác biệt so với bản Node local

| Tính năng | Node local | Streamlit + Supabase |
|---|---|---|
| Lưu trữ | SQLite file | Supabase Postgres (cloud) |
| Truy cập từ xa | ❌ chỉ localhost | ✅ mọi nơi |
| Luyện nói bằng micro | ✅ Web Speech API | ❌ (giới hạn nền tảng) |
| Nghe file audio upload | ✅ | ⚠️ chỉ bản rút gọn |
| Chạy offline | ✅ | ❌ cần internet |

Cả hai bản dùng chung thuật toán SRS và logic AI; dữ liệu đã migrate là như nhau.
