"""Check that LangChain's usage_metadata matches the provider's own usage numbers.

    python scripts/check_usage.py      # 3 real calls (~$0.0007) -> results/usage_check.txt

Our cost accounting trusts usage_metadata. This makes 3 real engine-shaped calls
and compares it, field by field, with the raw token_usage the provider returned in
the same response, so a mismatch would show up here before it skews a report.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from eval.common import load_dotenv, load_records  # noqa: E402

MESSAGES = ["c001", "c021", "c044"]  # one per script: English, Devanagari, romanized


def main() -> None:
    load_dotenv()
    from langchain_core.messages import HumanMessage, SystemMessage
    from engine.engine import SYSTEM_PROMPT, build_user_prompt
    from engine.extract import detect_language, extract_leads
    from engine.llm import LLM
    from engine.retrieve import Retriever

    llm, retriever = LLM(), Retriever()
    records = {r["id"]: r for r in load_records()}
    lines = [f"model: {llm.model}", "id   | usage_metadata in/out/cached | provider raw in/out/cached | match"]
    all_match = True
    for rid in MESSAGES:
        msg = records[rid]["message"]
        prompt = build_user_prompt(msg, [], retriever.search(msg), detect_language(msg), extract_leads(msg))
        result = llm._chat.invoke([SystemMessage(content=SYSTEM_PROMPT), HumanMessage(content=prompt)])
        raw = result["raw"]
        meta = raw.usage_metadata
        lc = (meta["input_tokens"], meta["output_tokens"], (meta.get("input_token_details") or {}).get("cache_read", 0))
        usage = raw.response_metadata["token_usage"]
        pv = (usage["prompt_tokens"], usage["completion_tokens"], (usage.get("prompt_tokens_details") or {}).get("cached_tokens", 0))
        all_match &= lc == pv
        lines.append(f"{rid} | {lc} | {pv} | {lc == pv}")
    lines.append(f"all match: {all_match}")
    out = ROOT / "results" / "usage_check.txt"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
