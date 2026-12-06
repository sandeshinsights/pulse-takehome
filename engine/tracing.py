"""Optional LangSmith tracing, off by default.

    ENGINE_TRACING=1  LANGSMITH_API_KEY=...  [LANGSMITH_PROJECT=pulse-engine]

When on, each message becomes one trace with child spans for extract, retrieve and
generate (the LangChain model call nests under generate automatically). When off,
`traced` returns the function unchanged, so there is no wrapper and no overhead, and
LANGSMITH_TRACING is forced to "false" so a globally set variable cannot start
sending customer messages to a third party by accident. Nothing in eval/ depends
on this module.
"""

from __future__ import annotations

import os

ENABLED = os.environ.get("ENGINE_TRACING") == "1"
if ENABLED:
    os.environ.setdefault("LANGSMITH_TRACING", "true")
    os.environ.setdefault("LANGSMITH_PROJECT", "pulse-engine")
else:
    os.environ["LANGSMITH_TRACING"] = "false"


def traced(name: str, run_type: str = "chain"):
    def decorate(fn):
        if not ENABLED:
            return fn
        from langsmith import traceable
        return traceable(name=name, run_type=run_type)(fn)
    return decorate
