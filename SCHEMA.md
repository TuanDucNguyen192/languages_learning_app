# 📚 Giải thích Schema — các bảng và cột của Language Tutor

Mọi bảng đều có cột **`lang`** (`en` hoặc `zh`) để tách kho tiếng Anh / tiếng Trung,
và **`created_at`** (thời điểm tạo — hệ thống tự điền).

---

## 1. `topics` — Chủ đề (thư mục lớn nhất)

| Cột | Ý nghĩa | Ví dụ |
|---|---|---|
| `id` | Khóa chính, tự tăng | `1` |
| `slug` | Tên định danh duy nhất (dùng làm khóa tra cứu, không hiện UI) | `en-daily-life-a1b2` |
| `name_vi` | Tên tiếng Việt (hiển thị) | `Đời sống hằng ngày` |
| `name_en` | Tên tiếng Anh / tên phụ | `Daily Life` |
| `icon` | Emoji hiển thị | `🏠` |
| `color` | Màu thẻ (hex) | `#3b82f6` |
| `description` | Mô tả ngắn | `Sinh hoạt, thói quen` |
| `order_index` | Thứ tự sắp xếp | `1` |
| `lang` | Ngôn ngữ của chủ đề | `en` / `zh` |

**Quan hệ:** xoá `topics` → xoá luôn toàn bộ `decks`, `words` bên trong (cascade).

---

## 2. `decks` — Phần học (tập từ vựng trong một chủ đề)

| Cột | Ý nghĩa | Ví dụ |
|---|---|---|
| `id` | Khóa chính | `5` |
| `topic_id` | Nối tới `topics.id` | `1` |
| `title` | Tên phần học | `Phần 1 · Thói quen & sinh hoạt` |
| `level` | Trình độ (EN: A1–C2 / ZH: HSK1–6) | `B1` / `HSK2` |
| `part_no` | Số thứ tự phần trong chủ đề | `1`, `2` |
| `description` | Mô tả | `NULL` |
| `order_index` | Thứ tự | `0` |

**Quan hệ:** 1 chủ đề có nhiều phần; 1 phần có nhiều từ.

---

## 3. `words` — Từ vựng (bảng trung tâm)

| Cột | Ý nghĩa | EN | ZH |
|---|---|---|---|
| `id` | Khóa chính | `42` | `42` |
| `deck_id` | Thuộc phần nào | `5` | `5` |
| `term` | **Chữ cần học** | `routine` | `起床` |
| `phonetic` | Phiên âm IPA | `/ruːˈtiːn/` | *(bỏ trống)* |
| `pinyin` | Phiên âm Hán Việt | *(bỏ trống)* | `qǐ chuáng` |
| `hanzi` | Chữ Hán riêng (dự phòng) | — | `起床` |
| `pos` | Từ loại | `n`, `v`, `adj` | `n`, `v` |
| `meaning_vi` | **Nghĩa tiếng Việt** | `thói quen hằng ngày` | `thức dậy` |
| `meaning_en` | Định nghĩa bằng ngôn ngữ đích | `a usual way of doing things` | `to get up` |
| `example_en` | **Câu ví dụ** (trong app, trường này là câu ví dụ cho cả 2 ngôn ngữ) | `My morning routine starts at six.` | `我每天七点起床。` |
| `example_vi` | Bản dịch câu ví dụ | `Thói quen buổi sáng của tôi bắt đầu lúc 6 giờ.` | `Tôi thức dậy lúc 7 giờ.` |
| `collocation` | Cụm từ thường đi kèm | `daily routine` | `早上起床` |
| `level` | Trình độ | `A1`–`C2` | `HSK1`–`HSK6` |
| `notes` | Ghi chú riêng | `đồng nghĩa: habit` | `cùng nghĩa 起床` |
| `lang` | Ngôn ngữ của từ (lấy tự động từ `decks`) | `en` | `zh` |

**Quan hệ:** xoá `decks` → xoá `words`; xoá `words` → xoá thẻ SRS + log của từ đó.

---

## 4. `srs_cards` — Thẻ ôn tập (não của thuật toán lặp lại ngắt quãng)

Mỗi từ có **1 thẻ** khi tạo. Thuật toán SM-2 quản lý khi nào ôn tiếp.

| Cột | Ý nghĩa | Giá trị |
|---|---|---|
| `id` | Khóa chính | `7` |
| `word_id` | Từ nào | `42` |
| `direction` | Chiều học | `en_vi` (ngoại ngữ → Việt) |
| `ease` | Hệ số dễ (càng cao càng dễ, càng thi thoảng ôn) | `2.5` (mặc định) |
| `interval` | Số ngày tới lần ôn kế | `1`, `4`, `21`, `180` |
| `repetitions` | Số lần đã ôn đúng liên tiếp | `3` |
| `lapses` | Số lần bị "quên" | `1` |
| `due_at` | Thời điểm đến hạn ôn | `2026-12-30 10:00` |
| `last_review` | Lần ôn gần nhất | `2026-12-27 10:00` |
| `state` | Trạng thái | `new` / `relearning` / `review` |

**Chấm điểm 4 mức** khi học: `0` Quên (interval về 0), `3` Khó (×1.2), `4` Được (×ease), `5` Dễ (×ease×1.3).

---

## 5. `review_logs` — Lịch sử từng lần ôn

| Cột | Ý nghĩa |
|---|---|
| `word_id`, `card_id` | Từ/thẻ được ôn |
| `direction` | Chiều học |
| `grade` | Điểm chấm (0/3/4/5) |
| `mode` | Nguồn: `flashcard`, `dictation`, `exam`… |
| `created_at` | Thời điểm |

Dùng để tính: chuỗi ngày học liên tiếp, số thẻ ôn hôm nay, độ chính xác 7 ngày.

---

## 6. `lessons` — Nội dung AI đã sinh (để xem lại)

| Cột | Ý nghĩa |
|---|---|
| `kind` | Loại: `dialogue` (hội thoại) / `listening` (bài nghe) / `speaking` (đề nói VSTEP) |
| `title` | Tên bài |
| `payload` | **Toàn bộ nội dung dạng JSON** (câu thoại, câu hỏi, đáp án, bài mẫu…) |
| `lang` | Ngôn ngữ |
| `deck_id`, `topic_id` | Nguồn từ vựng (tuỳ chọn) |

---

## 7. `writing_tasks` — Đề bài luyện viết

| Cột | Ý nghĩa |
|---|---|
| `kind` | `letter` / `essay` / `paragraph` |
| `exam` | `vstep` / `hsk` / `general` |
| `task_no` | Task 1 (thư ~120 từ) / Task 2 (luận ~250 từ) |
| `prompt_vi` | Đề mô tả bằng tiếng Việt |
| `prompt_text` | Đ đề bằng ngôn ngữ đích |
| `requirements` | Danh sách yêu cầu (JSON) |
| `target_words` | Từ bắt buộc dùng (JSON) |
| `min_words`, `max_words` | Giới hạn độ dài |
| `sample`, `sample_vi` | Bài mẫu + bản dịch |

## 8. `writing_submissions` — Bài đã nộp + kết quả chấm

`content` (bài viết), `score` (0–100), `band` (B1/B2/C1…), `criteria` (JSON 4 tiêu chí),
`errors` (JSON danh sách lỗi), `corrected` (bài đã sửa), `word_count`.

---

## 9. `exam_papers` / `exam_attempts` — Đề thi VSTEP

| Bảng | Cột chính |
|---|---|
| `exam_papers` | `payload` (JSON toàn đề: nghe/đọc/viết/nói), `level`, `mode` (`mini`/`full`) |
| `exam_attempts` | `answers` (JSON), `listening_raw/max`, `reading_raw/max`, `writing_json` |

---

## 10. `dictation_logs` — Lịch sử nghe–viết

`word_id`, `mode` (`word`/`sentence`), `typed` (bạn gõ gì), `correct` (đúng sai), `score` (0–100).

---

## 11. `settings` — Cấu hình nhỏ (key-value)

VD: `tts_voice`, `tts_rate`. Hiện bản Streamlit chủ yếu đọc secrets, bảng này để dự phòng.
