"""Deterministic lead extraction and language detection. No model calls.

Design rule: precision over recall. A wrong phone number means calling a stranger
or believing we have a lead we don't, so whenever the evidence is ambiguous
(two different numbers, an order-id cue, a number the bot itself said) we return
None and let the conversation ask again.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import phonenumbers

from engine.schemas import LeadFields
from engine.tracing import traced

PROFILE = json.loads((Path(__file__).resolve().parent.parent / "business_profile.json").read_text(encoding="utf-8"))
DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")

# ---------------------------------------------------------------- language

# Romanized-Nepali function words and very common verbs. A Latin-script message
# needs two distinct hits to count as Nepali; one hit alone ("ma", "ho") is too
# easy to get from English or a name.
ROMAN_NEPALI_WORDS = {
    "cha", "chha", "chaa", "xa", "chaina", "chhaina", "xaina", "ma", "ko", "ki", "kati", "ho", "ra",
    "pani", "bata", "kun", "kaha", "kahile", "garna", "garne", "garnu", "milcha", "milchha", "milne",
    "milxa", "khulcha", "khulchha", "parcha", "parchha", "huncha", "hunchha", "hudaina", "mero",
    "tapai", "tapaiko", "hamro", "naam", "sanga", "dinus", "chahanchu", "chahincha", "baje", "samma",
    "dekhi", "bhanda", "aaitabar", "aitabar", "sombar", "sanibar", "shanibar", "yo", "tyo", "lai",
    "le", "ni", "ta", "hajur", "dai", "didi", "kasari", "kina", "kati", "ek", "dui", "matra", "matrai",
}
_DEVA = re.compile(r"[ऀ-ॿ]")
_LATIN_WORD = re.compile(r"[A-Za-z]+")
_DEVA_WORD = re.compile(r"[ऀ-ॣॱ-ॿ]+")


def detect_language(text: str) -> str:
    """en | ne_deva | ne_latin | mixed, from Unicode ranges plus a word list.

    Mixed needs at least two words in each script, so a stray "PF-20481" in a
    Devanagari message or one Nepali word in English doesn't flip the label.
    """
    deva_words = len(_DEVA_WORD.findall(text))
    latin_words = [w.lower() for w in _LATIN_WORD.findall(text)]
    if deva_words >= 2 and len(latin_words) >= 2:
        return "mixed"
    if deva_words and deva_words >= len(latin_words):
        return "ne_deva"
    hits = {w for w in latin_words if w in ROMAN_NEPALI_WORDS}
    return "ne_latin" if len(hits) >= 2 else "en"


def reply_script_for(lang: str) -> str:
    """Script the reply should use; mixed messages are answered in Latin (either passes)."""
    return "devanagari" if lang == "ne_deva" else "latin"


# ---------------------------------------------------------------- phone

DIGIT_WORDS = {
    # romanized
    "shunya": "0", "sunya": "0", "sunna": "0", "shunna": "0", "zero": "0",
    "ek": "1", "dui": "2", "do": "2", "tin": "3", "teen": "3", "char": "4", "chaar": "4",
    "panch": "5", "paanch": "5", "pach": "5", "chha": "6", "cha": "6", "xa": "6",
    "saat": "7", "sat": "7", "aath": "8", "aat": "8", "nau": "9", "nou": "9",
    # Devanagari
    "शून्य": "0", "शुन्य": "0", "सुन्य": "0", "एक": "1", "दुई": "2", "तीन": "3", "तिन": "3",
    "चार": "4", "पाँच": "5", "पांच": "5", "छ": "6", "सात": "7", "आठ": "8", "नौ": "9",
}
# These double as "is" in Nepali ("number 98... cha"), so they only count as a digit
# when another digit word follows. Otherwise c057's trailing "cha" becomes an 11th digit.
AMBIGUOUS_DIGIT_WORDS = {"cha", "chha", "xa", "छ"}

# A number right after one of these is an identifier, not a phone.
ID_CUES = {"order", "id", "membership", "member", "ref", "reference", "invoice", "receipt",
           "transaction", "txn", "account", "acc", "pan", "booking", "ticket",
           "अर्डर", "सदस्यता", "आईडी", "रसिद", "कारोबार"}

_TOKEN = re.compile(r"[0-9]+|[A-Za-z]+|[ऀ-ॣॱ-ॿ]+|[^\s]")


def _tokens(text: str) -> list[str]:
    return _TOKEN.findall(text.translate(DEVANAGARI_DIGITS))


def _is_separator(tok: str) -> bool:
    """Punctuation, brackets, emoji: anything that is neither a digit nor a letter."""
    return not tok[0].isalnum() and not _DEVA.match(tok)


def _digit_runs(tokens: list[str]) -> list[tuple[int, list[str]]]:
    """Split the token stream into runs of numerals or of spelled digits.

    Returns (index of first token, [digit groups]). Numerals and spelled words are
    never mixed in one run: "can u do 60000" must not become "260000".
    """
    runs, i = [], 0
    while i < len(tokens):
        kind = "num" if tokens[i].isdigit() else "word" if _word_digit(tokens, i) else None
        if kind is None:
            i += 1
            continue
        start, groups = i, []
        while i < len(tokens):
            tok = tokens[i]
            if kind == "num" and tok.isdigit():
                groups.append(tok)
            elif kind == "word" and _word_digit(tokens, i):
                groups.append(DIGIT_WORDS[tok.lower()])
            elif not _is_separator(tok):
                break
            i += 1
        runs.append((start, groups))
    return runs


def _word_digit(tokens: list[str], i: int) -> bool:
    word = tokens[i].lower()
    if word not in DIGIT_WORDS:
        return False
    if word in AMBIGUOUS_DIGIT_WORDS:
        nxt = next((t for t in tokens[i + 1:] if not _is_separator(t)), "")
        return nxt.lower() in DIGIT_WORDS
    return True


def normalise_phone(digits: str) -> str | None:
    """Valid Nepali number in canonical form, else None.

    Two checks, both required:
    * the tenant's rule (business_profile.json): 97/98 mobile or Kathmandu 01 landline.
      It defines what counts as a lead here, and is stricter than the country plan:
      phonenumbers accepts 961 (Smart Telecom) and other districts' landlines.
    * Google's phonenumbers metadata for region NP: rejects ranges that are not
      allocated, e.g. 973, 977-979, 983, 987, 989, which the 9[78] pattern accepts.
    """
    if len(digits) == 13 and digits.startswith("977"):
        digits = digits[3:]
    if not (re.fullmatch(r"9[78]\d{8}", digits) or re.fullmatch(r"01\d{7}", digits)):
        return None
    return digits if phonenumbers.is_valid_number(phonenumbers.parse(digits, "NP")) else None


def _candidates(groups: list[str]) -> list[str]:
    """Valid numbers formed by whole consecutive groups.

    Joining on whole groups lets "984 - 102 - 3344" work while "1,000 and 9841234567"
    (two numbers that happen to be adjacent) still yields only the real phone.
    """
    found = []
    for i in range(len(groups)):
        joined = ""
        for j in range(i, len(groups)):
            joined += groups[j]
            if len(joined) > 13:
                break
            phone = normalise_phone(joined)
            if phone:
                found.append(phone)
    return found


BUSINESS_NUMBERS = {normalise_phone(re.sub(r"\D", "", n)) for n in PROFILE["business_contact_numbers"]}


def _preceded_by_id_cue(tokens: list[str], start: int) -> bool:
    """Only the two words right before the number: "Order id 98..." or "सदस्यता नम्बर 98..."
    are ids, but "I want membership, my number 98..." is a phone."""
    words = [t.lower() for t in tokens[max(0, start - 4):start] if not _is_separator(t)]
    return any(w in ID_CUES for w in words[-2:])


def phones_in(text: str) -> list[tuple[str, bool]]:
    """All valid numbers in the text, each with whether an id cue precedes it."""
    tokens = _tokens(text)
    out = []
    for start, groups in _digit_runs(tokens):
        for phone in _candidates(groups):
            out.append((phone, _preceded_by_id_cue(tokens, start)))
    return out


def extract_phone(message: str, history: list[dict] | None = None) -> str | None:
    """The customer's phone, or None when absent or ambiguous."""
    bot_numbers = {p for turn in history or [] if turn["role"] == "bot" for p, _ in phones_in(turn["text"])}
    keep = {p for p, id_cue in phones_in(message)
            if not id_cue and p not in BUSINESS_NUMBERS and p not in bot_numbers}
    return keep.pop() if len(keep) == 1 else None


# ---------------------------------------------------------------- branch

BRANCH_ALIASES = {
    "Thamel": ["thamel", "thamal", "thammel", "tamel", "thamell", "थमेल", "ठमेल", "थामेल"],
    "Baluwatar": ["baluwatar", "baluatar", "baluwater", "baluwtar", "baluwataar", "balwatar",
                  "baluwator", "baluwatr", "बालुवाटार", "बालुवाटर", "बालुवटार"],
    "Jhamsikhel": ["jhamsikhel", "jhamsikel", "jhamshikhel", "jhamsekhel", "jhamsikhyal",
                   "jhamsi khel", "jhamsikhe", "झम्सिखेल", "झमसिखेल", "झम्सीखेल"],
}
INTEREST_CUES = ["join", "interested", "prefer", "preferred", "sign up", "signup", "want", "book",
                 "chahanchu", "chahancha", "garna", "linchu", "लिन", "चाहन्छु", "जोइन", "रोज्छु"]


def _branch_positions(text: str) -> dict[str, int]:
    """First character offset of each branch mentioned."""
    lower, found = text.lower(), {}
    for branch, aliases in BRANCH_ALIASES.items():
        for alias in aliases:
            pattern = rf"\b{re.escape(alias)}" if alias.isascii() else re.escape(alias)
            m = re.search(pattern, lower)
            if m and (branch not in found or m.start() < found[branch]):
                found[branch] = m.start()
    return found


def extract_branch(message: str) -> str | None:
    """The branch the customer names, or None.

    With two or more branches named we only pick one if an interest cue sits right
    before it ("I'm near Thamel but want to join Baluwatar"); a comparison question
    ("does Thamel or Baluwatar have a sauna?") stays None.
    """
    found = _branch_positions(message)
    if len(found) <= 1:
        return next(iter(found), None)
    lower = message.lower()
    picked = {b for b, pos in found.items()
              if any(cue in lower[max(0, pos - 25):pos] for cue in INTEREST_CUES)}
    return picked.pop() if len(picked) == 1 else None


# ---------------------------------------------------------------- name

_NOT_A_NAME = {"looking", "interested", "planning", "moving", "from", "a", "an", "the", "not", "new",
               "here", "calling", "writing", "going", "trying", "member", "student", "sorry", "fine", "ok"}
_LATIN_NAME = r"([A-Z][a-z]+(?: [A-Z][a-z]+){0,2})"
_NAME_PATTERNS = [
    # Cue is case-insensitive, the name itself must be capitalised (scoped (?i:) flag),
    # otherwise "My name is Sabina Rai and ..." captures "Sabina Rai and".
    re.compile(r"\b(?i:my name is) " + _LATIN_NAME),
    re.compile(r"\b(?i:i'm|i am|this is) " + _LATIN_NAME),
    # Romanized: "mero naam Bikash Karki ho" (any case: people often type it lowercase)
    re.compile(r"\b(?:mero )?naam ([A-Za-z]+(?: [A-Za-z]+){0,2}?) (?:ho|hun|hu)\b", re.IGNORECASE),
    # Devanagari: "मेरो नाम सुमन थापा हो" / "मेरो नाम अनिता गुरुङ।". Python's \b does not
    # work after Devanagari vowel signs, so the end is an explicit lookahead.
    re.compile(r"मेरो नाम ([ऀ-ॣॱ-ॿ]+(?: [ऀ-ॣॱ-ॿ]+){0,2}?)"
               r"(?:\s+(?:हो|हुँ)(?![ऀ-ॣॱ-ॿ])|\s*[।,]|\s*$)"),
]


def extract_name(message: str) -> str | None:
    """Name from explicit self-introduction cues only; never guessed from capitalisation alone."""
    for pattern in _NAME_PATTERNS:
        m = pattern.search(message)
        if not m:
            continue
        name = m.group(1).strip()
        if name.split()[0].lower() in _NOT_A_NAME:
            continue
        return name
    return None


@traced("extract")
def extract_leads(message: str, history: list[dict] | None = None) -> LeadFields:
    return LeadFields(name=extract_name(message), phone=extract_phone(message, history),
                      preferred_branch=extract_branch(message))
