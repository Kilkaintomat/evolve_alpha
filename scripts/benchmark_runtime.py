#!/usr/bin/env python
"""Offline direct-transport versus engine-bridge benchmark (no model/API requests)."""
import argparse
import asyncio
import json
from pathlib import Path
import statistics
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from pydantic import BaseModel
from alpha_runtime.llm_transport import TransportChat


class Output(BaseModel):
    code: str


async def benchmark(requests, concurrency, delay):
    class Mock:
        def complete(self, request):
            return {"content": '{"code":"def entrypoint(context):\\n    return context[\\"close\\"]"}'}

        async def acomplete(self, request):
            await asyncio.sleep(delay)
            return self.complete(request)

    transport = Mock()
    chat = TransportChat(transport, model="offline", temperature=0., max_tokens=100, request_timeout=10)
    request = chat.request("x" * 20000, Output.model_json_schema())
    structured = chat.with_structured_output(Output)

    async def measure(wrapped):
        sem = asyncio.Semaphore(concurrency)
        async def one():
            async with sem:
                if wrapped:
                    return await structured.ainvoke(request["messages"][0]["content"])
                return await transport.acomplete(request)
        start = time.perf_counter()
        await asyncio.gather(*(one() for _ in range(requests)))
        return time.perf_counter() - start

    await measure(True)  # warm imports and runnable machinery
    direct, wrapped = [], []
    for _ in range(5):
        direct.append(await measure(False))
        wrapped.append(await measure(True))
    d, w = statistics.median(direct), statistics.median(wrapped)
    return {"requests": requests, "concurrency": concurrency, "mock_delay_seconds": delay,
            "direct_seconds": round(d, 6), "bridge_seconds": round(w, 6),
            "overhead_ms_per_request": round((w - d) * 1000 / requests, 4),
            "note": "Synthetic transport overhead; does not measure model generation speed."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--requests", type=int, default=64)
    parser.add_argument("--concurrency", type=int, default=8)
    parser.add_argument("--delay", type=float, default=.02)
    a = parser.parse_args()
    if min(a.requests, a.concurrency) < 1 or a.delay < 0:
        parser.error("requests/concurrency >=1, delay >=0")
    print(json.dumps(asyncio.run(benchmark(a.requests, a.concurrency, a.delay)), indent=2))


if __name__ == "__main__":
    main()
