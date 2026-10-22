"""Отпечаток панели и состояния дерева для паспорта прогона (experiments/exp_N/run_meta.json).

Панель лежит вне git (data/panel/* в .gitignore, файлы пересобираются scripts/build_panel.py),
поэтому по коммиту одному нельзя сказать, на каких данных считался архив. Здесь берётся
sha256 каждого файла панели плюс число баров, имён и границы дат, и всё это сворачивается в
один общий отпечаток. Рядом пишется состояние дерева: коммит, ветка и признак незакоммиченных
правок. Двух записей достаточно, чтобы прогон восстановить: коммит даёт код, отпечаток даёт
данные, признак dirty честно говорит, что код в момент запуска коммиту не соответствовал.

Запуск отдельно (посмотреть, что запишется):
    PYTHONPATH=src .venv/bin/python scripts/panel_fingerprint.py [data/panel]
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pandas as pd

PARTS = ("train", "val", "test")
_CHUNK = 1 << 20


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(_CHUNK), b""):
            h.update(block)
    return h.hexdigest()


def panel_fingerprint(panel_dir: Path | str, parts: tuple[str, ...] = PARTS) -> dict:
    """sha256 и форма каждого куска панели плюс сводный отпечаток по ним."""
    panel_dir = Path(panel_dir)
    out: dict[str, dict] = {}
    for part in parts:
        p = panel_dir / f"{part}.parquet"
        if not p.exists():
            continue
        idx = pd.read_parquet(p, columns=[]).index
        begins = idx.get_level_values("begin")
        out[part] = {
            "sha256": file_sha256(p),
            "bytes": p.stat().st_size,
            "rows": int(len(idx)),
            "names": int(idx.get_level_values("secid").nunique()),
            "bars": int(begins.nunique()),
            "first_bar": str(begins.min().date()) if len(begins) else "",
            "last_bar": str(begins.max().date()) if len(begins) else "",
        }
    joint = hashlib.sha256()
    for part in parts:
        if part in out:
            joint.update(f"{part}:{out[part]['sha256']}".encode())
    from foundation.panel_contract import verify_certificate
    contract = verify_certificate(panel_dir)
    return {"dir": str(panel_dir), "parts": out, "digest": joint.hexdigest(), "unit_contract": contract}


def _git(root: Path, *args: str) -> str:
    try:
        r = subprocess.run(["git", "-C", str(root), *args],
                           capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return ""
    return r.stdout.strip() if r.returncode == 0 else ""


def repo_state(root: Path | str) -> dict:
    """Коммит, ветка и признак незакоммиченных правок рабочего дерева."""
    root = Path(root)
    commit = _git(root, "rev-parse", "HEAD")
    status = _git(root, "status", "--porcelain")
    manifest = root / "SOURCE_MANIFEST.json"
    if not commit and manifest.is_file():
        source = json.loads(manifest.read_text())
        declared = source.get("commit", "")
        changed = [p for p, digest in source.get("files", {}).items()
                   if not (root / p).is_file() or file_sha256(root / p) != digest]
        return {"commit": declared, "branch": source.get("branch", ""),
                "dirty": bool(changed) or not bool(declared), "dirty_files": len(changed),
                "source": "verified archive manifest"}

    return {
        "commit": commit,
        "branch": _git(root, "rev-parse", "--abbrev-ref", "HEAD"),
        "dirty": bool(status.strip()),
        "dirty_files": len([ln for ln in status.splitlines() if ln.strip()]),
    }


def run_stamp(root: Path | str, panel_dir: Path | str) -> dict:
    return {"repo": repo_state(root), "panel": panel_fingerprint(panel_dir),
            "evaluation_contract": evaluation_contract(root)}


def evaluation_contract(root):
    # Prevent a resumed archive from mixing old glued calendars with corrected scoring.
    modules = ("alpha_factors/context.py", "alpha_factors/validate.py", "alpha_factors/helper.py", "foundation/splits.py",
               "foundation/eval_protocol.py", "foundation/data_schema.py", "foundation/panel_contract.py",
               "foundation/panel_loader.py", "factor_research/ic_metrics.py",
               "factor_portfolio/topk_sim.py", "factor_portfolio/beta_neutral.py")
    from foundation.objective import objective_fingerprint
    from foundation.costs import evaluation_costs
    from foundation.eval_protocol import EVAL_PROTOCOL
    from foundation.annualization import ANNUAL_BARS
    from factor_portfolio import beta_neutral as b2
    import os
    from foundation.trading_calendar import policy
    modules += ("foundation/objective.py", "foundation/costs.py", "foundation/trading_calendar.py", "foundation/behavior_axes.py")
    from foundation.seed_grid import fingerprint
    grid = os.environ.get("ALPHA_BEHAVIOR_KNOTS")
    return {"version": 5, "grid": fingerprint(grid) if grid else None,
            "calendar": policy(), "custom_objective": objective_fingerprint(),
            "costs": evaluation_costs(),
            "protocol": EVAL_PROTOCOL.fingerprint(), "annual_bars": ANNUAL_BARS,
            "extra_columns": os.getenv("ALPHA_PANEL_EXTRA_PREFIX", ""),
            "b2": {key: getattr(b2, key) for key in ("TOP_K", "N_DROP", "CAP", "MAX_PASSES", "TOL", "MIN_BETA_BARS")},
            "sources": {name: file_sha256(Path(root) / "src" / name) for name in modules}}


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    panel_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else root / "data" / "panel"
    print(json.dumps(run_stamp(root, panel_dir), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
