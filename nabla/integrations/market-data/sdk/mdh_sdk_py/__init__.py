"""Expose the top-level imports used by the upstream generated stubs."""
from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parent
GENERATED_DIR = ROOT_DIR / "generated"
if str(GENERATED_DIR) not in sys.path:
    sys.path.append(str(GENERATED_DIR))
