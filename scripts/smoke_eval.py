"""Score the configured seed pool on the configured data, without LLM requests."""
from __future__ import annotations
import sys
from preflight import main

if __name__ == "__main__":
    if "--config" not in sys.argv:
        sys.argv += ["--config", "configs/run.yaml"]
    if "--fitness" not in sys.argv:
        sys.argv.append("--fitness")
    raise SystemExit(main())
