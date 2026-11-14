"""Reverses UTF-8 misdecoding into CP1251 Cyrillic/Greek ligatures produced by pypdf."""

from __future__ import annotations

_CP1251_INDICATORS = ("вЂ", "в€", "ПЃ", "ПЂ", "О±", "ОІ", "Оі", "Оґ")


def repair_encoding(text: str) -> str:
    """Reverse UTF-8 -> cp1251 misdecoding produced by pypdf on some PDFs."""
    if not text:
        return text
    if not any(ind in text for ind in _CP1251_INDICATORS):
        return text
    try:
        return text.encode("cp1251").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return text
