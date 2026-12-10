"""Launch evolution-prompt-builder from the paired evolution engine."""
from pathlib import Path
import sys

NABLA = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(NABLA / "scripts"))
from evolution_engine import invoke

if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] != ["launch"]:
        args.insert(0, "prepare")
    raise SystemExit(invoke(NABLA, "evolution_prompt_builder.py", *args))
