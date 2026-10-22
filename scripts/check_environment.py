#!/usr/bin/env python
"""Local dependency/service checks. Does not contact an LLM or start services."""
import argparse
import importlib
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("MPLCONFIGDIR", str(ROOT / ".cache/matplotlib"))
os.environ.setdefault("XDG_CACHE_HOME", str(ROOT / ".cache"))
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "src/gigaevo_core")]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--evolution", action="store_true", help="also require Redis and LLM credentials")
    ap.add_argument("--tmux", action="store_true", help="also require tmux for detached runs")
    ap.add_argument("--resources-only", action="store_true", help="check available disk/RAM without requiring LLM/Redis")
    a = ap.parse_args()
    errors = []
    from alpha_runtime.reproducibility import check_resources
    try:
        available = check_resources(ROOT)
        print(f"resources: {available}")
    except ValueError as exc:
        errors.append(str(exc))
    if a.resources_only:
        for error in errors:
            print("FAIL " + error, file=sys.stderr)
        return int(bool(errors))
    if sys.version_info[:2] != (3, 12):
        errors.append(f"Python 3.12 required; found {sys.version.split()[0]}")
    for name in ("numpy", "pandas", "pyarrow", "scipy", "yaml", "redis", "hydra", "alpha_pipeline.builder", "alpha_runtime.llm"):
        try:
            module = importlib.import_module(name)
            print(f"OK {name} {getattr(module, '__version__', '')}")
        except Exception as exc:
            errors.append(f"{name}: {type(exc).__name__}: {exc}")
    if a.evolution or a.tmux:
        redis = os.environ.get("ALPHA_REDIS_SERVER") or shutil.which("redis-server")
        if not redis and (ROOT / ".venv/bin/redis-server").is_file():
            redis = str(ROOT / ".venv/bin/redis-server")
        tmux = shutil.which("tmux") or (str(Path.home() / "miniforge3/bin/tmux") if (Path.home() / "miniforge3/bin/tmux").is_file() else None)
        if not redis or not Path(redis).is_file() or not os.access(redis, os.X_OK):
            errors.append("redis-server missing; install it or set ALPHA_REDIS_SERVER")
        if a.tmux and not tmux:
            errors.append("tmux missing; install it for detached evolution runs")
        try:
            from alpha_runtime.llm import check_access_config
            check_access_config()
        except Exception as exc:
            errors.append(f"LLM configuration: {type(exc).__name__}; see docs/llm.md")
    for error in errors:
        print("FAIL " + error, file=sys.stderr)
    print("environment OK" if not errors else f"environment failed: {len(errors)} issue(s)")
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
