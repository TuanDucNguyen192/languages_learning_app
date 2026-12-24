"""
Chuyen du lieu tu SQLite (app local) sang Supabase.

Chuẩn bị:
  1. Chay supabase/schema.sql trong Supabase SQL Editor truoc.
  2. Tao file streamlit-app/.env (xem .env.example).

Chay:
  .venv\\Scripts\\python.exe migrate_sqlite_to_supabase.py
"""
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from supabase import create_client
import sqlite3

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")

URL = os.getenv("SUPABASE_URL", "").rstrip("/")
KEY = os.getenv("SUPABASE_SERVICE_KEY") or os.getenv("SUPABASE_ANON_KEY") or ""
DB_PATH = os.getenv("SQLITE_PATH", str(ROOT.parent / "data" / "english-tutor.db"))

BATCH = 200

if not URL or not KEY:
    print("Thieu SUPABASE_URL / SUPABASE_KEY trong .env")
    sys.exit(1)

sb = create_client(URL, KEY)


def iso(dt: str | None) -> str | None:
    """SQLite 'YYYY-MM-DD HH:MM:SS' -> ISO 8601 cho Postgres."""
    if not dt:
        return None
    return dt.replace(" ", "T") + ("" if dt.endswith("Z") else "Z")


def rows_of(sql: str):
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    try:
        return [dict(r) for r in con.execute(sql).fetchall()]
    finally:
        con.close()


def upload_rows(table: str, rows: list[dict], remap=None):
    total = 0
    for i in range(0, len(rows), BATCH):
        chunk = rows[i : i + BATCH]
        if remap:
            chunk = [remap(r) for r in chunk]
        if not chunk:
            continue
        sb.table(table).upsert(chunk).execute()
        total += len(chunk)
        print(f"  {table}: {total}/{len(rows)}")
    return total


def main():
    if not Path(DB_PATH).exists():
        print(f"Khong tim thay SQLite: {DB_PATH}")
        sys.exit(1)

    print(f"Nguon: {DB_PATH}")
    print(f"Dich : {URL}\n")

    id_map_topics: dict[int, int] = {}
    id_map_decks: dict[int, int] = {}
    id_map_words: dict[int, int] = {}

    # 1) Topics
    topics = rows_of("SELECT * FROM topics ORDER BY id")
    print(f"topics: {len(topics)} dong")
    for t in topics:
        old = t.pop("id")
        t.pop("created_at", None)
        r = sb.table("topics").insert(t).execute()
        id_map_topics[old] = r.data[0]["id"]
    print(f"  -> {len(id_map_topics)} da chuyen\n")

    # 2) Decks
    decks = rows_of("SELECT * FROM decks ORDER BY id")
    print(f"decks: {len(decks)} dong")
    for d in decks:
        old = d.pop("id")
        d["topic_id"] = id_map_topics[d.pop("topic_id")]
        d.pop("created_at", None)
        r = sb.table("decks").insert(d).execute()
        id_map_decks[old] = r.data[0]["id"]
    print(f"  -> {len(id_map_decks)} da chuyen\n")

    # 3) Words
    words = rows_of("SELECT * FROM words ORDER BY id")
    print(f"words: {len(words)} dong")
    for w in words:
        old = w.pop("id")
        w["deck_id"] = id_map_decks[w.pop("deck_id")]
        w.pop("created_at", None)
        r = sb.table("words").insert(w).execute()
        id_map_words[old] = r.data[0]["id"]
    print(f"  -> {len(id_map_words)} da chuyen\n")

    # 4) SRS cards
    cards = rows_of("SELECT * FROM srs_cards")
    print(f"srs_cards: {len(cards)} dong")
    payload = []
    for c in cards:
        c.pop("id")
        if c.get("word_id") not in id_map_words:
            continue
        c["word_id"] = id_map_words[c["word_id"]]
        c["due_at"] = iso(c.get("due_at"))
        c["last_review"] = iso(c.get("last_review"))
        payload.append(c)
    upload_rows("srs_cards", payload)
    print()

    # 5) Review logs
    logs = rows_of("SELECT * FROM review_logs ORDER BY id")
    print(f"review_logs: {len(logs)} dong")
    payload = []
    for l in logs:
        l.pop("id")
        wid = l.get("word_id")
        if wid not in id_map_words:
            continue
        l["word_id"] = id_map_words[wid]
        l["card_id"] = None  # card id cu khong map duoc 1-1
        l["created_at"] = iso(l.get("created_at"))
        payload.append(l)
    upload_rows("review_logs", payload)
    print()

    # 6) Lessons
    lessons = rows_of("SELECT * FROM lessons ORDER BY id")
    print(f"lessons: {len(lessons)} dong")
    payload = []
    for l in lessons:
        l.pop("id")
        if l.get("deck_id") in id_map_decks:
            l["deck_id"] = id_map_decks[l["deck_id"]]
        else:
            l["deck_id"] = None
        try:
            l["payload"] = __import__("json").loads(l["payload"])
        except Exception:
            l["payload"] = {}
        payload.append(l)
    upload_rows("lessons", payload)
    print()

    # 7) Writing tasks + submissions
    wtasks = rows_of("SELECT * FROM writing_tasks ORDER BY id")
    print(f"writing_tasks: {len(wtasks)} dong")
    map_tasks: dict[int, int] = {}
    for t in wtasks:
        old = t.pop("id")
        t["deck_id"] = id_map_decks.get(t.pop("deck_id")) if t.get("deck_id") else None
        t.pop("created_at", None)
        import json as _json

        for field in ("requirements", "target_words"):
            try:
                t[field] = _json.loads(t.get(field) or "[]")
            except Exception:
                t[field] = []
        r = sb.table("writing_tasks").insert(t).execute()
        map_tasks[old] = r.data[0]["id"]

    wsubs = rows_of("SELECT * FROM writing_submissions ORDER BY id")
    print(f"writing_submissions: {len(wsubs)} dong")
    import json as _json

    payload = []
    for s in wsubs:
        s.pop("id")
        s.pop("created_at", None)
        s["task_id"] = map_tasks.get(s.get("task_id"))
        for field in ("criteria", "errors", "strengths", "improvements"):
            try:
                s[field] = _json.loads(s.get(field) or "null")
            except Exception:
                s[field] = None
        payload.append(s)
    upload_rows("writing_submissions", payload)
    print()

    # 8) Exam papers + attempts
    exams = rows_of("SELECT * FROM exam_papers ORDER BY id")
    print(f"exam_papers: {len(exams)} dong")
    map_exams: dict[int, int] = {}
    for e in exams:
        old = e.pop("id")
        e.pop("created_at", None)
        try:
            e["payload"] = _json.loads(e["payload"])
        except Exception:
            e["payload"] = {}
        r = sb.table("exam_papers").insert(e).execute()
        map_exams[old] = r.data[0]["id"]

    attempts = rows_of("SELECT * FROM exam_attempts ORDER BY id")
    print(f"exam_attempts: {len(attempts)} dong")
    payload = []
    for a in attempts:
        a.pop("id")
        a.pop("created_at", None)
        a["paper_id"] = map_exams.get(a.get("paper_id"))
        if a["paper_id"] is None:
            continue
        for field in ("answers", "writing_json"):
            try:
                a[field] = _json.loads(a.get(field) or "null")
            except Exception:
                a[field] = None
        payload.append(a)
    upload_rows("exam_attempts", payload)
    print()

    # 9) Dictation logs
    dlogs = rows_of("SELECT * FROM dictation_logs ORDER BY id")
    print(f"dictation_logs: {len(dlogs)} dong")
    payload = []
    for d in dlogs:
        d.pop("id")
        if d.get("word_id") not in id_map_words:
            continue
        d["word_id"] = id_map_words[d["word_id"]]
        d["created_at"] = iso(d.get("created_at"))
        payload.append(d)
    upload_rows("dictation_logs", payload)
    print()

    # 10) Settings
    settings = rows_of("SELECT * FROM settings")
    print(f"settings: {len(settings)} dong")
    if settings:
        sb.table("settings").upsert(settings).execute()

    # File audio: chi liet ke vi phai upload nhi phan len Storage
    audios = rows_of("SELECT id, title, filename FROM audio_lessons")
    if audios:
        print(f"\nLuu y: {len(audios)} file nghe can chuyen thu cong:")
        for a in audios:
            src = ROOT.parent / "data" / "audio"
            print(f"  - #{a['id']} {a['title']} ({a['filename']}) trong {src}")

    print("\n=== HOAN THANH MIGRATION ===")
    print("Kiem tra lai bang Statistics trong Supabase Dashboard.")


if __name__ == "__main__":
    main()
