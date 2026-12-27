-- ============================================================
--  SỬA QUYỀN TRUY CẬP CHO APP LANGUAGE TUTOR (bản cá nhân)
--  Chạy 1 lần trong Supabase SQL Editor.
--  An toàn để chạy lại nhiều lần (không gây lỗi).
-- ============================================================

-- 1. Cấp quyền đọc/ghi cho role anon + authenticated (key publishable = anon)
GRANT USAGE ON SCHEMA public TO anon, authenticated;
GRANT ALL ON ALL TABLES IN SCHEMA public TO anon, authenticated;
GRANT ALL ON ALL SEQUENCES IN SCHEMA public TO anon, authenticated;

ALTER DEFAULT PRIVILEGES IN SCHEMA public
  GRANT ALL ON TABLES TO anon, authenticated;
ALTER DEFAULT PRIVILEGES IN SCHEMA public
  GRANT ALL ON SEQUENCES TO anon, authenticated;

-- 2. Tắt RLS trên mọi bảng public (app cá nhân, không phân quyền theo user)
--    Khi tạo bảng qua Table Editor, RLS bật mặc định mà không có policy
--    => mọi thao tác ghi bị chặn (lỗi 42501). Khối này tắt cho toàn bộ bảng hiện có.
DO $$
DECLARE r RECORD;
BEGIN
  FOR r IN (SELECT tablename FROM pg_tables WHERE schemaname = 'public')
  LOOP
    EXECUTE format('ALTER TABLE public.%I DISABLE ROW LEVEL SECURITY', r.tablename);
  END LOOP;
END $$;

-- 3. (Tuỳ chọn) Kiểm tra nhanh sau khi chạy:
--    SELECT tablename, relrowsecurity FROM pg_tables t
--    JOIN pg_class c ON c.relname = t.tablename
--    WHERE t.schemaname = 'public';
--    Cột relrowsecurity phải là 'f' (false) cho mọi bảng.
