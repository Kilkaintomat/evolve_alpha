#!/usr/bin/env python
"""Restrict this process and its children to N available logical CPUs (Linux)."""
import os
import sys


def main():
    count = int(sys.argv[1])
    if not hasattr(os, "sched_getaffinity"):
        sys.exit("--cpus requires Linux CPU affinity; use --dags 1 --parallel 1 on this OS")
    allowed = sorted(os.sched_getaffinity(0))
    if not 1 <= count <= len(allowed):
        sys.exit(f"--cpus must be between 1 and {len(allowed)} available logical CPUs")
    chosen = allowed[:count]
    os.sched_setaffinity(0, chosen)
    os.environ["ALPHA_CPU_BOUND"] = str(count)
    print(f"CPU affinity: {chosen}", flush=True)
    os.execvp(sys.argv[2], sys.argv[2:])


if __name__ == "__main__":
    main()
