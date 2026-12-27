"""
Kiểm tra Supabase end-to-end. Chạy:
  .venv\\Scripts\\python.exe verify_supabase.py
"""
import os
import socket
import sys

import requests
from dotenv import load_dotenv

load_dotenv(".env")

URL = os.getenv("SUPABASE_URL", "").rstrip("/")
KEY = os.getenv("SUPABASE_SERVICE_KEY") or os.getenv("SUPABASE_ANON_KEY") or ""

OK, BAD = "✅", "❌"
problems = []

print("=" * 60)
print("KIỂM TRA SUPABASE")
print("=" * 60)

# ---------- 1. URL ----------
print(f"\n[1] URL: {URL or '(trống)'}")
if not URL:
    print(f"   {BAD} Chưa có SUPABASE_URL trong .env")
    problems.append("Thiếu SUPABASE_URL")
else:
    host = URL.replace("https://", "").replace("http://", "").split("/")[0]
    ref = host.split(".")[0]
    print(f"   Host: {host}")
    print(f"   Project ref: '{ref}' ({len(ref)} ký tự)")
    if len(ref) != 20 or not ref.isalnum():
        print(f"   {BAD} Project ref Supabase LUÔN dài đúng 20 ký tự chữ thường + số.")
        print(f"      '{ref}' ({len(ref)} ký tự) không phải ref hợp lệ → URL đang SAI.")
        problems.append("URL sai (ref không đúng 20 ký tự)")
    # DNS
    try:
        ip = socket.gethostbyname(host)
        print(f"   {OK} DNS phân giải được → IP {ip}")
    except OSError:
        print(f"   {BAD} DNS KHÔNG phân giải được '{host}' (domain không tồn tại).")
        problems.append("URL không tồn tại trong DNS")

# ---------- 2. Key ----------
print(f"\n[2] Key: {KEY[:16]}…{KEY[-6:] if len(KEY) > 22 else ''}" if KEY else "\n[2] Key: (trống)")
if not KEY:
    print(f"   {BAD} Chưa có key trong .env")
    problems.append("Thiếu key")
else:
    if KEY.startswith("sb_publishable_"):
        print(f"   {OK} Key dạng publishable (mới) — dùng được khi bảng chưa bật RLS")
    elif KEY.startswith("eyJ"):
        print(f"   {OK} Key dạng JWT (legacy anon/service_role)")
    elif KEY.startswith("sb_secret_"):
        print(f"   {OK} Key dạng secret (mới) — quyền đầy đủ")
    else:
        print(f"   {BAD} Key không nhận ra dạng chuẩn nào (sb_publishable_/sb_secret_/eyJ…)")
        problems.append("Key sai định dạng")

# ---------- 3. Gọi API thật ----------
if URL and KEY:
    print(f"\n[3] Gọi REST API: {URL}/rest/v1/topics")
    try:
        r = requests.get(
            f"{URL}/rest/v1/topics",
            headers={"apikey": KEY, "Authorization": f"Bearer {KEY}"},
            params={"select": "id", "limit": 1},
            timeout=20,
        )
        if r.status_code == 200:
            print(f"   {OK} HTTP 200 — Key HỢP LỆ với project này!")
            rows = r.json()
            print(f"   Bảng 'topics' tồn tại, hàng mẫu: {rows}")
        elif r.status_code == 401:
            print(f"   {BAD} HTTP 401 — KEY KHÔNG HỢP LỆ với URL này.")
            print(f"   Nguyên nhân: key thuộc project KHÁC, hoặc đã bị thu hồi/rotate.")
            print(f"   → Vào Dashboard của đúng project → Settings → API → copy lại key.")
            problems.append("Key không hợp lệ với project")
        elif r.status_code == 404:
            print(f"   {BAD} HTTP 404 — Key hợp lệ NHƯNG bảng 'topics' chưa tồn tại.")
            print(f"   → Bạn CHƯA chạy supabase/schema.sql trong SQL Editor!")
            problems.append("Chưa chạy schema.sql")
        else:
            print(f"   ⚠️ HTTP {r.status_code}: {r.text[:200]}")
            problems.append(f"HTTP {r.status_code}")
    except requests.exceptions.ConnectionError as e:
        print(f"   {BAD} Không kết nối được host: {e.__cause__}")
        problems.append("Host không truy cập được")
    except Exception as e:
        print(f"   {BAD} Lỗi: {e}")
        problems.append(str(e)[:100])

    # ---------- 4. Các bảng khác ----------
    if problems and not any("Key" in p for p in problems):
        print("\n[4] Kiểm tra các bảng còn lại:")
        for table in ("decks", "words", "srs_cards", "exam_papers", "lessons"):
            try:
                r = requests.get(
                    f"{URL}/rest/v1/{table}",
                    headers={"apikey": KEY, "Authorization": f"Bearer {KEY}"},
                    params={"select": "*", "limit": 1},
                    timeout=20,
                )
                mark = OK if r.status_code == 200 else BAD
                print(f"   {mark} {table}: HTTP {r.status_code}")
            except Exception as e:
                print(f"   {BAD} {table}: {e}")

print("\n" + "=" * 60)
if problems:
    print(f"CÓ {len(problems)} VẤN ĐỀ CẦN SỬA:")
    for i, p in enumerate(problems, 1):
        print(f"  {i}. {p}")
else:
    print("🎉 MỌI THỨ ĐỀU ỔN — Supabase sẵn sàng!")
print("=" * 60)
