"""Test nhập từ vựng hàng loạt trên Supabase thật."""
import sys

import db as database

print("=== TEST NHẬP TỪ VỰNG HÀNG LOẠT ===\n")

# 1. Tạo chủ đề + phần học test
t = database.create_topic("en", "Test Import", "Test Import", "🧪", "#888888", "")
topic_id = t["id"]
print(f"1. Tạo chủ đề test: id={topic_id}")

d = database.create_deck(topic_id, "Test Deck A", "B1")
deck_id = d["id"]
print(f"2. Tạo phần học test: id={deck_id}")

# 3. Nhập 3 từ (giống khi user dán CSV)
items = [
    {"term": "serendipity", "phonetic": "/ˌserənˈdipəti/", "pos": "n",
     "meaning_vi": "sự tình cờ may mắn", "meaning_en": "a lucky coincidence",
     "example_en": "Meeting her was pure serendipity.",
     "example_vi": "Gặp cô ấy là duyên tình cờ.", "collocation": "pure serendipity", "level": "C1"},
    {"term": "meticulous", "phonetic": "/məˈtɪkjələs/", "pos": "adj",
     "meaning_vi": "cẩn trọng tỉ mỉ", "meaning_en": "very careful",
     "example_en": "He is meticulous about details.",
     "example_vi": "Anh ấy tỉ mỉ trong chi tiết.", "collocation": "meticulous attention", "level": "B2"},
    {"term": "", "meaning_vi": "dòng rỗng"},  # phải bị bỏ qua
]
ins1, skip1 = database.bulk_create_words(deck_id, items)
print(f"3. Lần 1: thêm {ins1}, bỏ qua {skip1} (kỳ vọng 2 thêm, 1 bỏ)")
assert ins1 == 2, f"FAILED: inserted={ins1}"
assert skip1 == 1, f"FAILED: skipped={skip1}"

# 4. Nhập lại y hệt → tất cả bỏ qua (trùng)
ins2, skip2 = database.bulk_create_words(deck_id, items)
print(f"4. Lần 2 (trùng): thêm {ins2}, bỏ qua {skip2} (kỳ vọng 0, 3)")
assert ins2 == 0, f"FAILED: inserted={ins2}"

# 5. Đọc lại, kiểm tra giá trị + thẻ SRS được tạo
words = database.list_words("en", deck_id=deck_id)
print(f"5. Đọc lại: {len(words)} từ")
for w in words:
    print(f"   - {w['term']} | {w.get('meaning_vi')} | colloc={w.get('collocation')} | level={w.get('level')} | lang={w.get('lang')}")
assert len(words) == 2
ser = next(w for w in words if w["term"] == "serendipity")
assert ser["collocation"] == "pure serendipity"
assert ser["lang"] == "en"
assert ser["meaning_vi"] == "sự tình cờ may mắn"

# Thẻ SRS đã tạo cho từ mới?
cards = database.get_client().table("srs_cards").select("id,word_id").in_(
    "word_id", [w["id"] for w in words]
).execute().data or []
print(f"6. Thẻ SRS cho từ mới: {len(cards)} (kỳ vọng 2)")
assert len(cards) == 2

# 6b. Test tiếng Trung: tạo riêng CHỦ ĐỀ ZH (lang kế thừa từ chủ đề)
tz = database.create_topic("zh", "Test ZH Import", "Test ZH Import", "🧪", "#888888", "")
import atexit
atexit.register(lambda: database.delete_topic(tz["id"]))  # dọn kể cả test fail
dz = database.create_deck(tz["id"], "Test Deck ZH", "HSK2")
ins_z, skip_z = database.bulk_create_words(dz["id"], [
    {"term": "学习", "pinyin": "xué xí", "pos": "v", "meaning_vi": "học tập", "level": "HSK1"},
    {"term": "努力", "pinyin": "nǔ lì", "pos": "adj", "meaning_vi": "nỗ lực", "level": "HSK3"},
])
zw = database.list_words("zh", deck_id=dz["id"])
print(f"6b. ZH: thêm {ins_z} từ, đọc lại {len(zw)} từ")
for w in zw:
    print(f"   - {w['term']} | {w.get('pinyin')} | {w.get('meaning_vi')} | lang={w.get('lang')}")
assert ins_z == 2
assert len(zw) == 2, f"kỳ vọng 2 từ ZH, nhận {len(zw)}"
assert all(w["lang"] == "zh" for w in zw)
assert next(w for w in zw if w["term"] == "学习")["pinyin"] == "xué xí"

# 7. Dọn dẹp (xoá chủ đề xoá cascade tất cả)
database.delete_topic(topic_id)
after = database.list_words("en", deck_id=deck_id) if database.list_decks() else []
print("7. Đã xoá chủ đề test (cascade)")

print("\n=== TẤT CẢ PASS — nhập từ vựng hoạt động trên Supabase thật ===")
