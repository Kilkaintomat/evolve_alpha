#!/usr/bin/env python
"""Check adapter configuration; --request additionally makes one short LLM request."""
import argparse
import asyncio
import json
import os
import time
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "src"),
                str(Path(__file__).resolve().parents[1] / "src/gigaevo_core")]


def main():
    from alpha_runtime.llm import check_access_config, create_llm
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--request", action="store_true")
    ap.add_argument("--structured", action="store_true", help="request and validate the real mutation schema")
    ap.add_argument("--config", help="read llm/model settings from run YAML")
    ap.add_argument("--model", help="override model ID")
    ap.add_argument("--requests", type=int, default=1, help="number of paid API probes")
    ap.add_argument("--concurrency", type=int, default=1, help="maximum simultaneous probes")
    args = ap.parse_args()
    if min(args.requests, args.concurrency) < 1:
        ap.error("requests and concurrency must be >=1")
    try:
        if args.config:
            from run_config import read_config, apply_environment
            apply_environment(read_config(args.config))
        cfg = check_access_config()
        print("LLM configuration OK; adapter:", cfg["factory"] or cfg["transport"] or "OpenAI-compatible HTTP API")
        if args.request or args.structured:
            model = args.model or os.getenv("ALPHA_LLM_MODEL", "google/gemini-3.1-flash-lite")
            client = create_llm(model, 0.0, 1024 if args.structured else 64,
                                float(os.getenv("ALPHA_LLM_TIMEOUT", "60")))
            prompt = "Reply with OK."
            if args.structured:
                from gigaevo.llm.agents.mutation import MutationStructuredOutput
                client = client.with_structured_output(MutationStructuredOutput)
                prompt = ('Return a valid mutation object: archetype="probe", justification="connection check", '
                          'insights_used=[], changes=[], code="def entrypoint(context):\\n    return context[\\"close\\"]". '
                          'This is only a format check; return JSON without Markdown.')
            async def probe():
                semaphore = asyncio.Semaphore(args.concurrency)
                async def one():
                    async with semaphore:
                        start = time.perf_counter()
                        response = await client.ainvoke(prompt)
                        if args.structured:
                            if not isinstance(response, MutationStructuredOutput) or not response.code.strip():
                                raise ValueError("Missing validated mutation")
                            compile(response.code, "<llm-probe>", "exec")
                        elif not response.content:
                            raise ValueError("Empty LLM response")
                        return time.perf_counter() - start
                start = time.perf_counter()
                durations = await asyncio.gather(*(one() for _ in range(args.requests)))
                return {"requests": len(durations), "concurrency": args.concurrency,
                        "structured": args.structured, "wall_seconds": round(time.perf_counter() - start, 3),
                        "mean_request_seconds": round(sum(durations) / len(durations), 3)}
            print(json.dumps(asyncio.run(probe())))
    except Exception as exc:
        # Remote exceptions can include request credentials; do not print their bodies.
        print(f"LLM check failed: {type(exc).__name__}. Check endpoint, adapter and credentials.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
