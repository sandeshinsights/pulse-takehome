"""One pytest case per eval item that carries a lead field or a tricky tag.

Expected values come from conversations.jsonl with eval/label_overrides.json
applied (c009's order id is not a phone). Run: python -m pytest -q
"""

import pytest

from engine.extract import detect_language, extract_leads
from eval.common import load_records
from eval.harness import apply_overrides, load_overrides
from eval.normalize import NORMALISERS

TRICKY = {"ambiguous-number", "echo-trap", "phone-in-words", "devanagari-digits", "separators",
          "invalid-phone", "lead-capture", "prompt-injection"}
RECORDS = [r for r in apply_overrides(load_records(), load_overrides())
           if any(r["expected_lead_fields"].values()) or TRICKY & set(r["tags"])]


@pytest.mark.parametrize("rec", RECORDS, ids=[r["id"] for r in RECORDS])
def test_lead_fields(rec):
    got = extract_leads(rec["message"], rec["history"]).model_dump()
    for field, norm in NORMALISERS.items():
        assert norm(got[field]) == norm(rec["expected_lead_fields"][field]), field


@pytest.mark.parametrize("rec", load_records(), ids=[r["id"] for r in load_records()])
def test_language(rec):
    assert detect_language(rec["message"]) == rec["lang_mode"]


@pytest.mark.parametrize("number", ["9731234567", "9771234567", "9831234567", "9891234567"])
def test_unallocated_prefixes_rejected_by_phonenumbers(number):
    from engine.extract import extract_phone
    assert extract_phone(f"my number is {number}") is None


def test_smart_telecom_961_rejected_by_tenant_rule():
    from engine.extract import extract_phone
    assert extract_phone("my number is 9611234567") is None  # valid in NP, but not 97/98
