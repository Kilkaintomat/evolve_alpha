#!/usr/bin/env python
"""Opt-in embedding dependencies; preserve the pinned CPU runtime dependencies."""
import argparse
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--python", default=".venv/bin/python")
    ap.add_argument("--torch-backend", default="cpu", help="uv backend: cpu or an explicitly chosen CUDA/ROCm build")
    args = ap.parse_args()
    pins = [s for s in (ROOT / "requirements.runtime.lock.txt").read_text().splitlines()
            if s.strip() and not s.startswith(("#", "-"))]
    with tempfile.NamedTemporaryFile(mode="w", suffix=".txt") as constraints:
        constraints.write("\n".join(pins) + "\n")
        constraints.flush()
        subprocess.run(["uv", "pip", "install", "--python", args.python,
                        "--torch-backend", args.torch_backend,
                        "--constraint", constraints.name,
                        "-r", str(ROOT / "requirements.embeddings.txt")], check=True, cwd=ROOT)


if __name__ == "__main__":
    main()
