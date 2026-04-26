"""Валидация ввода: имя, телефон."""

from __future__ import annotations

import re

PHONE_RE = re.compile(r"[+\d][\d\s\-\(\)]{7,20}")


def normalize_phone(raw: str) -> str | None:
    """Возвращает E.164-подобную строку или None если не похоже на телефон."""
    if not raw:
        return None
    match = PHONE_RE.search(raw)
    if not match:
        return None
    digits = re.sub(r"\D", "", match.group(0))
    if len(digits) < 10 or len(digits) > 15:
        return None
    if len(digits) == 10:
        digits = "7" + digits
    if len(digits) == 11 and digits.startswith("8"):
        digits = "7" + digits[1:]
    return "+" + digits


def normalize_name(raw: str) -> str | None:
    cleaned = " ".join((raw or "").split())
    if len(cleaned) < 2 or len(cleaned) > 100:
        return None
    if not re.search(r"[A-Za-zА-Яа-яЁё]", cleaned):
        return None
    return cleaned


def normalize_inquiry(raw: str) -> str | None:
    cleaned = (raw or "").strip()
    if len(cleaned) < 3 or len(cleaned) > 2000:
        return None
    return cleaned
