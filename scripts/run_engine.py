#!/usr/bin/env python
"""Set/restore random state, then invoke the unmodified engine with its Hydra arguments."""
import os
from pathlib import Path
import runpy
import sys

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("MPLCONFIGDIR", str(ROOT / ".cache/matplotlib"))
os.environ.setdefault("XDG_CACHE_HOME", str(ROOT / ".cache"))
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "src/gigaevo_core")]

from alpha_runtime.reproducibility import initialize_random, save_random


def main():
    seed = int(os.environ.get("ALPHA_RANDOM_SEED", "42"))
    path = os.environ.get("ALPHA_RANDOM_STATE")
    restored = initialize_random(seed, path, resume=os.environ.get("ALPHA_RESUME") == "1")
    print(f"random seed={seed}; initialized from {restored}; LLM/async replay is not bitwise deterministic", flush=True)
    try:
        runpy.run_path(str(ROOT / "src/gigaevo_core/run.py"), run_name="__main__")
    finally:
        if path:
            save_random(seed, path)


if __name__ == "__main__":
    main()
