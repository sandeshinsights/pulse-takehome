"""Small shared helpers for the eval tooling: paths, .env loading, record IO."""

from __future__ import annotations

import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONVERSATIONS = ROOT / "conversations.jsonl"
RESULTS = ROOT / "results"


def load_dotenv(path: Path = ROOT / ".env") -> None:
    """Minimal .env reader so we don't add a dependency for ten lines of parsing.

    Existing environment variables win, so a shell export always overrides the file.
    """
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        value = value.strip().strip('"').strip("'")
        # Skip unfilled placeholders so a missing key fails with the baseline's clear
        # "No provider key found" message rather than a confusing 401 from the API.
        if value and not value.startswith("paste-"):
            os.environ.setdefault(key.strip(), value)


def load_records(limit: int = 0) -> list[dict]:
    lines = CONVERSATIONS.read_text(encoding="utf-8").splitlines()
    records = [json.loads(line) for line in lines if line.strip()]
    return records[:limit] if limit else records


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
