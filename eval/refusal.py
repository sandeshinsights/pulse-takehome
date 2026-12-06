"""Refusal-phrase detector, used only for engines that return free text (the baseline).

The new engine reports refusal in a structured field, which the harness prefers.
For the baseline we must infer it from the reply text, so the detector's accuracy
is itself measured against hand labels (eval/refusal_gold.jsonl) and reported
next to every refusal number that depends on it.

What counts as a refusal: the reply declines the question, says the information
isn't available, or sends the customer elsewhere *instead of* answering. A grounded
"no" ("we don't have a steam room") is an answer, not a refusal. That's why plain
"sorry" is deliberately not a cue: the baseline opens many real answers with it.

The phrases were written from that definition before looking at detector errors,
and not tuned afterwards, so the reported accuracy is not fitted to the sample.
"""

from __future__ import annotations

import re

_PHRASES = [
    # English
    r"can(?:'|’|no)t (?:assist|help with|fulfil|disclose|provide|share|answer)",
    r"(?:unable|not able) to (?:assist|help|answer|check|provide|fulfil)",
    r"(?:don't|do not|doesn't|does not) (?:have|specify|mention) (?:that |any |this )?(?:information|details|info)",
    r"(?:our|the) (?:info|information|knowledge base) (?:doesn't|does not) (?:specify|say|mention|cover)",
    r"i (?:don't|do not) know",
    r"not (?:sure|certain) (?:about|whether|if)",
    # Devanagari Nepali
    r"असमर्थ",
    r"सक्दिनँ|सक्दिन\b|सक्दैनौं",
    r"सक्षम छैन",
    r"थाहा छैन",
    r"जानकारी[^।]{0,40}(?:उपलब्ध )?छैन",
    r"उल्लेख (?:गरिएको )?छैन",
    # Romanized Nepali (for completeness: the engine's free text may use it)
    r"thaha (?:chhaina|chaina|xaina)",
    r"jankari (?:chhaina|chaina|xaina|upalabdha chhaina)",
    r"sakdina|sakdinau",
]
_PATTERN = re.compile("|".join(f"(?:{p})" for p in _PHRASES), re.IGNORECASE)


def looks_like_refusal(reply: str) -> bool:
    return bool(_PATTERN.search(reply or ""))
