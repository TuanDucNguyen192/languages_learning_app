"""Client DeepSeek — chat + JSON mode, xu ly reasoning model."""
from __future__ import annotations

import json
import re

import requests

import db as database


def chat(messages: list[dict], temperature: float = 0.7, max_tokens: int = 4000, json_mode: bool = False) -> str:
    key = database.deepseek_api_key()
    if not key:
        raise RuntimeError(
            "Chưa cấu hình DEEPSEEK_API_KEY. Đặt trong .env hoặc Streamlit secrets."
        )

    body = {
        "model": database.deepseek_model(),
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "stream": False,
    }
    if json_mode:
        body["response_format"] = {"type": "json_object"}

    res = requests.post(
        f"{database.deepseek_base_url()}/chat/completions",
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"},
        json=body,
        timeout=180,
    )
    if res.status_code == 401:
        raise RuntimeError("API key bị từ chối (401). Kiểm tra DEEPSEEK_API_KEY.")
    if res.status_code == 402:
        raise RuntimeError("Không đủ số dư (402). Nạp thêm credit DeepSeek.")
    if res.status_code == 429:
        raise RuntimeError("Bị giới hạn tần suất (429). Chờ 1 phút rồi thử lại.")
    if res.status_code >= 400:
        raise RuntimeError(f"API lỗi {res.status_code}: {res.text[:300]}")

    data = res.json()
    msg = (data.get("choices") or [{}])[0].get("message", {})
    content = msg.get("content") or ""
    reasoning = msg.get("reasoning_content") or ""

    if not content and reasoning:
        raise RuntimeError(
            "Model chỉ trả phần suy luận mà không có câu trả lời. Đổi model thường (deepseek-chat)."
        )
    return content


def chat_json(messages: list[dict], temperature: float = 0.8, max_tokens: int = 4000) -> dict:
    raw = chat(messages, temperature=temperature, max_tokens=max_tokens, json_mode=True)
    return parse_json(raw)


def parse_json(raw: str) -> dict:
    s = (raw or "").strip()
    fence = re.search(r"```(?:json)?\s*([\s\S]*?)```", s, re.I)
    if fence:
        s = fence.group(1).strip()
    try:
        return json.loads(s)
    except Exception:
        start = s.find("{")
        if start >= 0:
            end = s.rfind("}")
            if end > start:
                try:
                    return json.loads(s[start : end + 1])
                except Exception:
                    pass
        raise RuntimeError("Không đọc được JSON từ AI: " + s[:200])
