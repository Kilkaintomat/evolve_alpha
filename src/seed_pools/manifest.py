"""seed_pools.manifest: subset selection over generated Alpha158/101/191 pool files.

The generator (Wave 2) calls `write_manifest` to record which files a pool holds; downstream
tooling calls `select` to resolve a chosen subset to concrete file paths. Everything stays
inside `src/seed_pools/<pool>/` — this module never touches the live evolution seed directory
and imports nothing from the research substrate.
"""
from __future__ import annotations

import json
from pathlib import Path

# src/seed_pools/manifest.py -> parent is the package dir; each pool is a subdirectory of it.
PKG_DIR = Path(__file__).resolve().parent


def write_manifest(pool: str, files: list[str]) -> Path:
    """Write `src/seed_pools/<pool>/index.json` listing the pool's files; return its path."""
    pool_dir = PKG_DIR / pool
    pool_dir.mkdir(parents=True, exist_ok=True)
    names = sorted({Path(f).name for f in files})
    index = pool_dir / "index.json"
    index.write_text(json.dumps(
        {"pool": pool, "count": len(names), "files": names},
        indent=2, ensure_ascii=False, default=float))
    return index


def select(pool: str, subset: str | list[str] | None = None) -> list[Path]:
    """Resolve a pool subset to file paths under `src/seed_pools/<pool>/`.

    `subset=None` returns every file; a list matches by exact basename; a string matches by
    filename prefix (`startswith`). Order follows the deterministically sorted manifest.
    """
    pool_dir = PKG_DIR / pool
    names: list[str] = json.loads((pool_dir / "index.json").read_text())["files"]
    if subset is None:
        chosen = names
    elif isinstance(subset, str):
        chosen = [n for n in names if n.startswith(subset)]
    else:
        wanted = set(subset)
        chosen = [n for n in names if n in wanted]
    return [pool_dir / n for n in chosen]
