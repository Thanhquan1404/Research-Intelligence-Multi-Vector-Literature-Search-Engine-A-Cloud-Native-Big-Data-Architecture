"""Fuzzy matching comparisons between PDF outline titles and document text lines."""

from __future__ import annotations


def fuzzy_match(norm_heading: str, norm_line: str) -> bool:
    """Compare normalized outline heading against a normalized body line."""
    if not norm_heading or not norm_line:
        return False
    if norm_heading == norm_line:
        return True
    if len(norm_heading) < 5:
        return False
    if norm_line.startswith(norm_heading):
        return True
    if abs(len(norm_line) - len(norm_heading)) > 15:
        return False
    return norm_heading in norm_line or norm_line in norm_heading
