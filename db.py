"""
Lop truy cap Supabase cho Language Tutor (Streamlit).
Giu y nghia cac ham giong server/routes/* cua ban Node de logic khac biet it nhat.

Cach cau hinh:
  - .env (local): SUPABASE_URL, SUPABASE_SERVICE_KEY (hoac SUPABASE_ANON_KEY), DEEPSEEK_API_KEY
  - Streamlit Cloud: st.secrets["SUPABASE_URL"], ["SUPABASE_SERVICE_KEY"], ...
"""
from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from typing import Any

from dotenv import load_dotenv, find_dotenv

# --- Cau hinh: an toan voi ca local (.env) va Streamlit Cloud (secrets.toml) ---

load_dotenv(find_dotenv(usecwd=True))

# Ten chuan -> cac ten thay thế được chấp nhận (VD: bạn có thể dùng SUPABASE_KEY, AI_API_KEY...)
_KEY_CANDIDATES: dict[str, tuple[str, ...]] = {
    "SUPABASE_URL": ("SUPABASE_URL",),
    "SUPABASE_SERVICE_KEY": (
        "SUPABASE_SERVICE_KEY",
        "SUPABASE_KEY",
        "SUPABASE_ANON_KEY",
        "SUPABASE_PUBLISHABLE_KEY",
    ),
    "DEEPSEEK_API_KEY": ("DEEPSEEK_API_KEY", "AI_API_KEY", "DEEPSEEK_KEY"),
    "DEEPSEEK_BASE_URL": ("DEEPSEEK_BASE_URL", "AI_BASE_URL"),
    "DEEPSEEK_MODEL": ("DEEPSEEK_MODEL", "AI_MODEL"),
}


def _lookup(candidates: tuple[str, ...]) -> tuple[str, str]:
    """Tim gia tri theo thu tu uu tien trong `candidates`: secrets trước, env sau.
    Tra ve (value, alias_da_khop)."""
    try:
        import streamlit as st

        sk = st.secrets
        for name in candidates:
            try:
                if name in sk:
                    v = str(sk[name]).strip()
                    if v:
                        return v, name
            except Exception:
                pass
    except Exception:
        pass
    for name in candidates:
        v = os.getenv(name, "").strip()
        if v:
            return v, name
    return "", ""


def _secret(name: str, default: str = "") -> str:
    candidates = _KEY_CANDIDATES.get(name, (name,))
    v, _src = _lookup(candidates)
    return v or default


def _secrets_keys() -> set[str]:
    """Danh sach ten key co trong st.secrets (chi ten, khong lay gia tri)."""
    try:
        import streamlit as st

        return {str(k) for k in st.secrets.keys()}
    except Exception:
        return set()


def config_status() -> dict:
    """Chẩn đoán cấu hình: key nào có (kể cả tên thay thế), lấy từ đâu.
    Giá trị chỉ xem đầu/cuối, không hiển thị đầy đủ."""
    secrets_keys = _secrets_keys()

    out: dict[str, Any] = {}
    for canonical, candidates in _KEY_CANDIDATES.items():
        v, alias = _lookup(candidates)
        if not v:
            out[canonical] = {
                "found": False,
                "source": "",
                "preview": "",
                "alias": None,
                "placeholder": False,
            }
            continue

        placeholder = any(h in v.lower() for h in ("xxxx", "your-key", "your_key", "changeme", "sk-your"))
        out[canonical] = {
            "found": True,
            "source": "secrets" if secrets_keys and alias in secrets_keys else "env",
            "preview": (v[:6] + "…" + v[-4:]) if len(v) > 12 else "(quá ngắn)",
            "alias": alias if alias != canonical else None,
            "placeholder": placeholder,
        }

    out["_secrets_keys"] = sorted(secrets_keys)
    return out


@lru_cache(maxsize=1)
def get_client():
    from supabase import create_client

    url, _ = _lookup(_KEY_CANDIDATES["SUPABASE_URL"])
    key, _ = _lookup(_KEY_CANDIDATES["SUPABASE_SERVICE_KEY"])
    if not url or not key:
        raise RuntimeError("Chưa cấu hình Supabase (thiếu SUPABASE_URL hoặc key)")
    return create_client(url, key)


def deepseek_api_key() -> str:
    v, _ = _lookup(_KEY_CANDIDATES["DEEPSEEK_API_KEY"])
    return v.strip()


def deepseek_base_url() -> str:
    v, _ = _lookup(_KEY_CANDIDATES["DEEPSEEK_BASE_URL"])
    return (v or "https://api.deepseek.com").rstrip("/")


def deepseek_model() -> str:
    v, _ = _lookup(_KEY_CANDIDATES["DEEPSEEK_MODEL"])
    return (v or "deepseek-chat").strip()


LANGS = ("en", "zh")


def normalize_lang(v) -> str:
    return v if v in LANGS else "en"


# ============================================================
#                        TOPICS / DECKS
# ============================================================


def list_topics(lang: str) -> list[dict]:
    sb = get_client()
    res = (
        sb.table("topics")
        .select("*, decks(count)")
        .eq("lang", normalize_lang(lang))
        .order("order_index")
        .execute()
    )
    out = []
    for t in res.data or []:
        t = dict(t)
        decks = t.pop("decks", None)
        t["deck_count"] = decks[0]["count"] if decks else 0
        out.append(t)
    return out


def create_topic(lang: str, name_vi: str, name_en: str, icon: str, color: str, description: str) -> dict:
    sb = get_client()
    max_row = (
        sb.table("topics").select("order_index").eq("lang", lang).order("order_index", desc=True).limit(1).execute()
    )
    next_order = (max_row.data[0]["order_index"] + 1) if max_row.data else 1
    slug = f"{lang}-{name_en.lower().replace(' ', '-')[:30]}-{datetime.now().strftime('%H%M%S')}"
    res = (
        sb.table("topics")
        .insert(
            {
                "slug": slug,
                "name_vi": name_vi,
                "name_en": name_en,
                "icon": icon or "📘",
                "color": color or "#3b82f6",
                "description": description or None,
                "order_index": next_order,
                "lang": normalize_lang(lang),
            }
        )
        .execute()
    )
    return res.data[0]


def delete_topic(topic_id: int):
    get_client().table("topics").delete().eq("id", topic_id).execute()


def list_decks(lang: str | None = None, topic_id: int | None = None) -> list[dict]:
    sb = get_client()
    q = sb.table("decks").select(
        "*, topics!inner(name_vi, icon, color, lang), words(count)"
    )
    if topic_id:
        q = q.eq("topic_id", topic_id)
    if lang:
        q = q.eq("topics.lang", normalize_lang(lang))
    res = q.order("part_no").execute()
    out = []
    for d in res.data or []:
        d = dict(d)
        topic = d.pop("topics", {}) or {}
        words = d.pop("words", None)
        d["topic_name_vi"] = topic.get("name_vi")
        d["topic_icon"] = topic.get("icon")
        d["topic_color"] = topic.get("color")
        d["lang"] = topic.get("lang")
        d["word_count"] = words[0]["count"] if words else 0
        out.append(d)
    return out


def create_deck(topic_id: int, title: str, level: str, part_no: int | None = None) -> dict:
    sb = get_client()
    if not part_no:
        rows = sb.table("decks").select("part_no").eq("topic_id", topic_id).order("part_no", desc=True).limit(1).execute()
        part_no = (rows.data[0]["part_no"] + 1) if rows.data else 1
    res = sb.table("decks").insert({"topic_id": topic_id, "title": title, "level": level, "part_no": part_no}).execute()
    return res.data[0]


def delete_deck(deck_id: int):
    get_client().table("decks").delete().eq("id", deck_id).execute()


# ============================================================
#                          WORDS
# ============================================================

WORD_FIELDS = (
    "term",
    "phonetic",
    "pinyin",
    "hanzi",
    "pos",
    "meaning_vi",
    "meaning_en",
    "example_en",
    "example_vi",
    "collocation",
    "level",
    "notes",
)


def list_words(lang: str, deck_id: int | None = None, topic_id: int | None = None, q: str = "") -> list[dict]:
    sb = get_client()
    sel = "*, decks!inner(id, title, part_no, topics!inner(id, name_vi, icon, lang))"
    query = sb.table("words").select(sel).eq("lang", normalize_lang(lang))
    if deck_id:
        query = query.eq("deck_id", deck_id)
    if topic_id:
        query = query.eq("decks.topic_id", topic_id)
    if q:
        query = query.or_(f"term.ilike.%{q}%,meaning_vi.ilike.%{q}%,meaning_en.ilike.%{q}%")
    res = query.order("id").limit(2000).execute()
    items = []
    for w in res.data or []:
        w = dict(w)
        deck = w.pop("decks", {}) or {}
        topic = deck.pop("topics", {}) or {}
        w["deck_title"] = deck.get("title")
        w["part_no"] = deck.get("part_no")
        w["topic_name_vi"] = topic.get("name_vi")
        w["topic_icon"] = topic.get("icon")
        items.append(w)
    return items


def create_word(deck_id: int, data: dict) -> dict:
    sb = get_client()
    # Lang lay tu deck
    deck = sb.table("decks").select("id, topics!inner(lang)").eq("id", deck_id).limit(1).execute()
    if not deck.data:
        raise RuntimeError("Không tìm thấy phần học")
    lang = deck.data[0]["topics"]["lang"]
    row = {"deck_id": deck_id, "lang": lang}
    for f in WORD_FIELDS:
        v = (data.get(f) or "").strip() if isinstance(data.get(f), str) else data.get(f)
        row[f] = v or None
    if not row.get("term"):
        raise RuntimeError("Thiếu từ vựng (term)")
    res = sb.table("words").insert(row).execute()
    word = res.data[0]
    ensure_card(word["id"])
    return word


def bulk_create_words(deck_id: int, items: list[dict]) -> tuple[int, int]:
    """Nhập hàng loạt từ vào 1 phần học.
    Trả về (số từ đã thêm, số từ bỏ qua do trùng)."""
    sb = get_client()
    deck = sb.table("decks").select("id, topics!inner(lang)").eq("id", deck_id).limit(1).execute()
    if not deck.data:
        raise RuntimeError("Không tìm thấy phần học")
    lang = deck.data[0]["topics"]["lang"]

    # Danh sách từ đã có trong phần này (để bỏ qua trùng)
    existing_rows = sb.table("words").select("term").eq("deck_id", deck_id).execute().data or []
    existing = {w["term"].strip().lower() for w in existing_rows}

    rows = []
    skipped = 0
    for it in items:
        term = (it.get("term") or "").strip()
        if not term or term.lower() in existing:
            skipped += 1
            continue
        row = {"deck_id": deck_id, "lang": lang}
        for f in WORD_FIELDS:
            v = it.get(f)
            v = (v or "").strip() if isinstance(v, str) else v
            row[f] = v or None
        rows.append(row)
        existing.add(term.lower())

    if not rows:
        return 0, skipped

    # Chèn theo lô 200 dòng
    inserted = []
    for i in range(0, len(rows), 200):
        chunk = rows[i : i + 200]
        res = sb.table("words").insert(chunk).execute()
        inserted.extend(res.data or [])

    # Tạo thẻ SRS cho các từ mới (theo lô)
    word_ids = [w["id"] for w in inserted]
    if word_ids:
        have = {
            c["word_id"]
            for c in sb.table("srs_cards").select("word_id").in_("word_id", word_ids).execute().data or []
        }
        missing = [{"word_id": wid} for wid in word_ids if wid not in have]
        for i in range(0, len(missing), 200):
            sb.table("srs_cards").insert(missing[i : i + 200]).execute()

    return len(inserted), skipped


def update_word(word_id: int, data: dict) -> dict:
    sb = get_client()
    row = {}
    for f in WORD_FIELDS:
        if f in data:
            v = (data.get(f) or "").strip() if isinstance(data.get(f), str) else data.get(f)
            row[f] = v or None
    if data.get("term") is not None and str(data["term"]).strip():
        row["term"] = str(data["term"]).strip()
    if data.get("deck_id"):
        row["deck_id"] = int(data["deck_id"])
    res = sb.table("words").update(row).eq("id", word_id).execute()
    return res.data[0] if res.data else {}


def delete_word(word_id: int):
    get_client().table("words").delete().eq("id", word_id).execute()


# ============================================================
#                            SRS
# ============================================================


def ensure_card(word_id: int, direction: str = "en_vi"):
    sb = get_client()
    existing = (
        sb.table("srs_cards").select("id").eq("word_id", word_id).eq("direction", direction).limit(1).execute()
    )
    if not existing.data:
        sb.table("srs_cards").insert({"word_id": word_id, "direction": direction}).execute()


def get_queue(lang: str, deck_id: int | None = None, topic_id: int | None = None,
              mode: str = "mixed", direction: str = "en_vi", limit: int = 30) -> list[dict]:
    """Lay hang doi on tap: den han truoc, the moi sau."""
    sb = get_client()
    now = datetime.now(timezone.utc).isoformat()
    sel = (
        "*, words!inner(id, term, pinyin, phonetic, pos, meaning_vi, meaning_en, example_en, "
        "example_vi, collocation, level, lang, decks!inner(id, title, part_no, topics!inner(id, name_vi, icon, lang)))"
    )
    q = sb.table("srs_cards").select(sel).eq("direction", direction).eq("words.lang", normalize_lang(lang))
    if deck_id:
        q = q.eq("words.decks.id", deck_id)
    if topic_id:
        q = q.eq("words.decks.topic_id", topic_id)

    # Lay du roi loc/xeo phia client — tranh filter or_() voi timestamp chua "+00:00"
    # (PostgREST bi vo hieu hoa dau + trong query string)
    res = q.limit(500).execute()
    rows = [dict(r) for r in res.data or []]
    now = datetime.now(timezone.utc).isoformat()

    def is_due(c: dict) -> bool:
        return c["state"] != "new" and (c.get("due_at") or "") <= now

    if mode == "new":
        rows = [r for r in rows if r["state"] == "new"]
        rows.sort(key=lambda c: c.get("due_at") or "")
    elif mode == "due":
        rows = sorted([r for r in rows if is_due(r)], key=lambda c: c.get("due_at") or "")
    elif mode == "all":
        due = sorted([r for r in rows if is_due(r)], key=lambda c: c.get("due_at") or "")
        fresh = [r for r in rows if r["state"] == "new"]
        other = [r for r in rows if r["state"] not in ("new",) and not is_due(r)]
        rows = due + fresh + other
    else:  # mixed: den han truoc, the moi sau
        due = sorted([r for r in rows if is_due(r)], key=lambda c: c.get("due_at") or "")
        fresh = [r for r in rows if r["state"] == "new"]
        rows = due + fresh

    return rows[:limit]


def review_card(card_id: int, grade: int, mode: str = "flashcard") -> dict:
    """Cap nhat the theo SM-2 va ghi log. Grade: 0|3|4|5."""
    sb = get_client()
    card = sb.table("srs_cards").select("*").eq("id", card_id).limit(1).execute()
    if not card.data:
        raise RuntimeError("Không tìm thấy thẻ")
    card = card.data[0]

    from srs_logic import schedule  # local import de tranh vong lap

    next_state = schedule(card, grade)
    now = datetime.now(timezone.utc)

    sb.table("srs_cards").update(
        {
            "ease": next_state["ease"],
            "interval": next_state["interval"],
            "repetitions": next_state["repetitions"],
            "lapses": next_state["lapses"],
            "due_at": next_state["due_at"].isoformat(),
            "state": next_state["state"],
            "last_review": now.isoformat(),
        }
    ).eq("id", card_id).execute()

    sb.table("review_logs").insert(
        {"word_id": card["word_id"], "card_id": card_id, "direction": card["direction"], "grade": grade, "mode": mode}
    ).execute()
    return next_state


def stats(lang: str) -> dict:
    sb = get_client()
    lang = normalize_lang(lang)
    now = datetime.now(timezone.utc).isoformat()

    words = sb.table("words").select("id", count="exact").eq("lang", lang).execute()
    topics = sb.table("topics").select("id", count="exact").eq("lang", lang).execute()
    decks = sb.table("decks").select("id, topics!inner(lang)", count="exact").eq("topics.lang", lang).execute()

    cards = (
        sb.table("srs_cards")
        .select("state, interval, due_at, words!inner(lang)", count="exact")
        .eq("words.lang", lang)
        .execute()
    )
    total_cards = cards.count or 0
    new_cards = sum(1 for c in cards.data or [] if c["state"] == "new")
    learned = sum(1 for c in cards.data or [] if (c.get("interval") or 0) >= 3)
    mature = sum(1 for c in cards.data or [] if (c.get("interval") or 0) >= 21)
    due = sum(1 for c in cards.data or [] if (c["due_at"] or "") <= now and c["state"] != "new")

    day_ago = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
    logs = (
        sb.table("review_logs")
        .select("grade, created_at, words!inner(lang)")
        .eq("words.lang", lang)
        .gte("created_at", day_ago)
        .execute()
    )
    today_reviews = len(logs.data or [])
    today_correct = sum(1 for l in logs.data or [] if (l.get("grade") or 0) >= 3)

    return {
        "lang": lang,
        "totalWords": words.count or 0,
        "totalTopics": topics.count or 0,
        "totalDecks": decks.count or 0,
        "due": due,
        "newCards": new_cards,
        "learned": learned,
        "mature": mature,
        "todayReviews": today_reviews,
        "todayCorrect": today_correct,
    }


# ============================================================
#                   LESSONS / WRITING / EXAM
# ============================================================


def save_lesson(kind: str, title: str, payload: dict, lang: str, deck_id: int | None = None) -> int:
    sb = get_client()
    res = (
        sb.table("lessons")
        .insert({"kind": kind, "title": title, "payload": payload, "lang": normalize_lang(lang), "deck_id": deck_id})
        .execute()
    )
    return res.data[0]["id"]


def list_lessons(lang: str, kind: str | None = None, limit: int = 50) -> list[dict]:
    sb = get_client()
    q = sb.table("lessons").select("id, kind, title, lang, deck_id, created_at").eq("lang", normalize_lang(lang))
    if kind:
        q = q.eq("kind", kind)
    return (q.order("id", desc=True).limit(limit).execute()).data or []


def get_lesson(lesson_id: int) -> dict | None:
    res = get_client().table("lessons").select("*").eq("id", lesson_id).limit(1).execute()
    return res.data[0] if res.data else None


def delete_lesson(lesson_id: int):
    get_client().table("lessons").delete().eq("id", lesson_id).execute()


def save_writing_task(task: dict) -> int:
    res = get_client().table("writing_tasks").insert(task).execute()
    return res.data[0]["id"]


def save_writing_submission(sub: dict) -> int:
    res = get_client().table("writing_submissions").insert(sub).execute()
    return res.data[0]["id"]


def list_writing_submissions(lang: str) -> list[dict]:
    return (
        get_client()
        .table("writing_submissions")
        .select("*")
        .eq("lang", normalize_lang(lang))
        .order("id", desc=True)
        .limit(50)
        .execute()
    ).data or []


def save_exam_paper(title: str, level: str, mode: str, payload: dict) -> int:
    res = (
        get_client()
        .table("exam_papers")
        .insert({"title": title, "level": level, "mode": mode, "payload": payload, "lang": "en"})
        .execute()
    )
    return res.data[0]["id"]


def list_exam_papers() -> list[dict]:
    return (
        get_client()
        .table("exam_papers")
        .select("id, title, level, mode, created_at")
        .order("id", desc=True)
        .limit(50)
        .execute()
    ).data or []


def get_exam_paper(paper_id: int) -> dict | None:
    res = get_client().table("exam_papers").select("*").eq("id", paper_id).limit(1).execute()
    return res.data[0] if res.data else None


def save_exam_attempt(attempt: dict) -> int:
    res = get_client().table("exam_attempts").insert(attempt).execute()
    return res.data[0]["id"]


def save_dictation_log(word_id: int, mode: str, typed: str, correct: bool, score: int):
    get_client().table("dictation_logs").insert(
        {
            "word_id": word_id,
            "mode": mode,
            "typed": (typed or "")[:2000],
            "correct": 1 if correct else 0,  # cột là INTEGER, không nhận bool
            "score": int(score or 0),
        }
    ).execute()


def get_setting(key: str, default=None):
    res = get_client().table("settings").select("value").eq("key", key).limit(1).execute()
    return res.data[0]["value"] if res.data else default


def set_setting(key: str, value: str):
    get_client().table("settings").upsert({"key": key, "value": value}).execute()


def test_connection() -> str:
    """Kiem tra ket noi, tra ve thong bao ngan."""
    try:
        sb = get_client()
        sb.table("settings").select("key").limit(1).execute()
        return "✅ Kết nối Supabase OK"
    except Exception as e:
        return f"❌ Lỗi kết nối: {e}"
