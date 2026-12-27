"""Test luong hoc the + dictation tren Supabase that."""
import sys
from datetime import datetime, timedelta, timezone

import db as database

print("=== TEST FLOW HOC THE + DICTATION ===\n")

# 0. Dọn dẹp test lần trước (nếu script từng fail giữa chừng)
for t_old in database.list_topics("en"):
    if t_old["name_vi"] == "Flow Test":
        database.delete_topic(t_old["id"])
        print(f"(dọn: xoá topic test cũ id={t_old['id']})")

# 1. Tao topic/deck/word test (neu RLS van bat se bao loi ngay)
topic_id = None
try:
    t = database.create_topic("en", "Flow Test", "Flow Test", "🧪", "#888888", "")
    topic_id = t["id"]
    import atexit
    atexit.register(lambda: database.delete_topic(topic_id))  # dọn luôn kể cả test fail
    d = database.create_deck(t["id"], "Flow Deck", "B1")
    w = database.create_word(d["id"], {
        "term": "flowtest", "meaning_vi": "từ test luồng",
        "example_en": "This is a flow test sentence.", "example_vi": "Đây là câu test luồng.",
        "level": "B1",
    })
    print(f"1. Tao topic={t['id']} deck={d['id']} word={w['id']}")
except Exception as e:
    print(f"1. FAIL — RLS/chưa chạy fix-permissions.sql: {e}")
    sys.exit(1)

# 2. get_queue: the moi phai xuat hien
q = database.get_queue("en", mode="mixed", direction="en_vi", limit=30)
mine = [c for c in q if c["words"]["term"] == "flowtest"]
print(f"2. get_queue: tổng {len(q)} thẻ, tìm thấy từ test: {len(mine)}")
assert mine, "Không tìm thấy thẻ từ test trong queue"

card = mine[0]
print(f"   card_id={card['id']} state={card['state']} due_at={card['due_at']}")
assert card["state"] == "new"

# 3. Chấm grade=4 → due_at phải chuyển tương lai, state=review, log được ghi
res = database.review_card(card["id"], 4)
print(f"3. review_card(4): interval={res['interval']} state={res['state']} due_at={res['due_at']}")
assert res["state"] == "review"
assert res["interval"] >= 1
assert res["due_at"] > datetime.now(timezone.utc)

logs = database.get_client().table("review_logs").select("id,grade").eq(
    "card_id", card["id"]).execute().data or []
print(f"   review_logs ghi: {len(logs)} bản ghi (kỳ vọng 1)")
assert len(logs) == 1

# 4. Queue mode=mixed sau khi chấm: thẻ đã review + due_at tương lai → KHÔNG còn ở đầu mixed
q2 = database.get_queue("en", mode="mixed", direction="en_vi", limit=30)
mine2 = [c for c in q2 if c["words"]["term"] == "flowtest"]
print(f"4. Sau chấm: từ test trong queue mixed = {len(mine2)} (kỳ vọng 0 — chưa đến hạn)")
assert not mine2, "Thẻ vừa chấm vẫn xuất hiện trong queue mixed"

# 5. mode=all phải thấy thẻ (state=review)
q3 = database.get_queue("en", mode="all", direction="en_vi", limit=100)
mine3 = [c for c in q3 if c["words"]["term"] == "flowtest"]
print(f"5. mode=all: thấy {len(mine3)} (kỳ vọng 1)")
assert len(mine3) == 1

# 6. Chấm grade=0 (quên) → due_at về ~10 phút sau, state=relearning
res0 = database.review_card(card["id"], 0)
print(f"6. review_card(0): state={res0['state']} lapses={res0['lapses']}")
assert res0["state"] == "relearning"

# 7. Sau quên: due_at = +10 phút (tương lai) → KHÔNG có trong queue mixed mới
#    (thẻ quay lại do UI đẩy về cuối phiên khi chấm, không phải do queue)
q4 = database.get_queue("en", mode="mixed", direction="en_vi", limit=30)
mine4 = [c for c in q4 if c["words"]["term"] == "flowtest"]
print(f"7. Sau quên: trong queue mixed = {len(mine4)} (kỳ vọng 0 — due_at tương lai)")
assert len(mine4) == 0, "Thẻ relearning không nên xuất hiện trong queue mới"
# Nhưng UI phải đẩy lại vào phiên: giả lập như Study page
st_queue = list(q4) + [mine[0]]  # card là object cũ
assert st_queue[-1]["id"] == card["id"]

# 8. Dictation log
database.save_dictation_log(w["id"], "word", "flowtest", True, 100)
dlogs = database.get_client().table("dictation_logs").select("id").eq(
    "word_id", w["id"]).execute().data or []
print(f"8. dictation_logs: {len(dlogs)} (kỳ vọng 1)")
assert len(dlogs) == 1

# 9. Dọn dẹp
if topic_id:
    database.delete_topic(topic_id)
print("9. Đã dọn dẹp (xoá topic cascade)")

print("\n=== TẤT CẢ PASS — luồng học thẻ hoạt động trên Supabase thật ===")
