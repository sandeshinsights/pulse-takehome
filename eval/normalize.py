"""Normalisation shared by every metric, so baseline and engine are scored identically."""

from __future__ import annotations

import re
import unicodedata

DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
BRANCHES = ("Thamel", "Baluwatar", "Jhamsikhel")


def ascii_digits(text: str) -> str:
    return text.translate(DEVANAGARI_DIGITS)


def norm_phone(value) -> str | None:
    """Digits only, Devanagari converted, +977 country code dropped.

    No validity check here on purpose: an invalid number the engine emitted is a
    wrong prediction and must be scored as one, not silently turned into null.
    """
    if not value:
        return None
    digits = re.sub(r"\D", "", ascii_digits(str(value)))
    if len(digits) == 13 and digits.startswith("977"):
        digits = digits[3:]
    return digits or None


def norm_name(value) -> str | None:
    """Case- and whitespace-insensitive; Devanagari kept as-is (NFC so equal strings compare equal)."""
    if not value:
        return None
    text = unicodedata.normalize("NFC", str(value)).strip(" .,!?;:\"'").casefold()
    return re.sub(r"\s+", " ", text) or None


def norm_branch(value) -> str | None:
    """Exact enum match only, per the spec; anything else counts as a wrong value."""
    if not value:
        return None
    return str(value).strip() or None


NORMALISERS = {"name": norm_name, "phone": norm_phone, "preferred_branch": norm_branch}


# ---------------------------------------------------------------- numbers

_THOUSANDS_COMMA = re.compile(r"(?<=\d),(?=\d{3}\b)")
_NUMBER = re.compile(r"\d+(?:\.\d+)?")


def numbers_in(text: str) -> set[str]:
    """Every number in the text as a canonical string.

    Devanagari digits -> ASCII, thousands commas removed, leading zeros dropped so
    "07:00" in the KB matches "7:00" in a reply. Times and phone numbers split on
    their separators ("21:30" -> {"21", "30"}); both sides split the same way, so
    the comparison stays fair.
    """
    text = _THOUSANDS_COMMA.sub("", ascii_digits(text or ""))
    out = set()
    for token in _NUMBER.findall(text):
        out.add(str(float(token)).rstrip("0").rstrip(".") if "." in token else str(int(token)))
    return out


# ---------------------------------------------------------------- script

def devanagari_share(text: str) -> float | None:
    """Share of letters that are Devanagari; None when the text has no letters."""
    letters = [ch for ch in text or "" if unicodedata.category(ch).startswith("L")]
    if not letters:
        return None
    deva = sum(1 for ch in letters if "ऀ" <= ch <= "ॿ")
    return deva / len(letters)


def reply_script(text: str) -> str | None:
    share = devanagari_share(text)
    if share is None:
        return None
    return "devanagari" if share >= 0.5 else "latin"
