"""Launch evolution-prompt-builder from the paired evolution engine."""
from pathlib import Path
import sys

NABLA = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(NABLA / "scripts"))
from evolution_engine import invoke

if __name__ == "__main__":
    raise SystemExit(invoke(NABLA, "evolution_prompt_builder.py", "prepare", *sys.argv[1:]))
