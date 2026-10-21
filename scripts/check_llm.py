#!/usr/bin/env python
"""Check adapter configuration; --request additionally makes one short LLM request."""
import argparse
import os
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "src"),
                str(Path(__file__).resolve().parents[1] / "src/gigaevo_core")]


def main():
    from alpha_runtime.llm import check_access_config, create_llm
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--request", action="store_true")
    ap.add_argument("--model", default=os.getenv("ALPHA_LLM_MODEL", "google/gemini-3.1-flash-lite"))
    args = ap.parse_args()
    try:
        cfg = check_access_config()
        print("LLM configuration OK; adapter:", cfg["factory"] or "OpenAI-compatible HTTP API")
        if args.request:
            response = create_llm(args.model, 0.0, 64, 60).invoke("Reply with OK.")
            print("LLM request OK; response received:", bool(response.content))
    except Exception as exc:
        # Remote exceptions can include request credentials; do not print their bodies.
        print(f"LLM check failed: {type(exc).__name__}. Check endpoint, adapter and credentials.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
