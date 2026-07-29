"""Seed-factor feature cache: run every alpha_448 seed once, store wide matrices.

Each seed is a file with ``entrypoint(panel) -> wide DataFrame`` (begin x secid).
The cache holds one float32 parquet per seed, masked by the liquid universe so
out-of-universe cells are NaN (same convention as the fitness contour).
"""
from __future__ import annotations

import importlib.util
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from foundation.universe import apply_universe, liquid_mask

ROOT = Path(__file__).resolve().parents[2]

# module-level state inherited by forked workers (Linux start method = fork)
_PANEL: pd.DataFrame | None = None
_COLUMNS: pd.Index | None = None
_OUT_DIR: Path | None = None


def seed_files(pool: str = "alpha_448") -> list[Path]:
    return sorted((ROOT / "src" / "seed_pools" / pool).glob("seed_*.py"))


def _load_entrypoint(path: Path):
    if str(ROOT / "src" / "alpha_factors") not in sys.path:
        sys.path.insert(0, str(ROOT / "src" / "alpha_factors"))
    spec = importlib.util.spec_from_file_location(f"ts_seed_{path.stem}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.entrypoint


def compute_seed_factor(seed_path: Path, panel: pd.DataFrame,
                        columns: pd.Index | None = None) -> pd.DataFrame:
    """Run one seed against the panel; wide float frame masked by the universe."""
    if columns is None:
        columns = panel["ret"].unstack("secid").columns
    F = _load_entrypoint(seed_path)(panel)
    if isinstance(F, pd.Series):
        F = F.unstack("secid")
    F = F.astype(float).reindex(columns=columns)
    return apply_universe(F, panel)


def _worker(seed_path_str: str) -> tuple[str, str, float]:
    path = Path(seed_path_str)
    try:
        F = compute_seed_factor(path, _PANEL, _COLUMNS)
        mask = liquid_mask(_PANEL)
        cov = (F.notna() & mask).sum(axis=1) / mask.sum(axis=1).replace(0, np.nan)
        coverage = float(cov.dropna().mean() or 0.0)
        F.astype("float32").to_parquet(_OUT_DIR / f"{path.stem}.parquet")
        return path.stem, "ok", coverage
    except Exception as exc:  # noqa: BLE001 - a seed may be inapplicable to the panel
        return path.stem, f"error: {type(exc).__name__}: {exc}", 0.0


def build_feature_cache(panel: pd.DataFrame, out_dir: Path, *,
                        pool: str = "alpha_448", procs: int = 8,
                        files: list[Path] | None = None) -> dict:
    """Compute and store all seed matrices; returns and writes a manifest."""
    global _PANEL, _COLUMNS, _OUT_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    files = files if files is not None else seed_files(pool)
    todo = [f for f in files if not (out_dir / f"{f.stem}.parquet").exists()]

    _PANEL = panel
    _COLUMNS = panel["ret"].unstack("secid").columns
    _OUT_DIR = out_dir

    results: dict[str, dict] = {}
    manifest_path = out_dir / "manifest.json"
    if manifest_path.exists():
        results = json.loads(manifest_path.read_text()).get("seeds", {})

    if todo:
        if procs <= 1:
            rows = [_worker(str(f)) for f in todo]
        else:
            with ProcessPoolExecutor(max_workers=procs) as ex:
                rows = list(ex.map(_worker, [str(f) for f in todo], chunksize=4))
        for stem, status, coverage in rows:
            results[stem] = {"status": status, "coverage": coverage}

    for f in files:                       # register cache files from earlier runs
        if f.stem not in results and (out_dir / f"{f.stem}.parquet").exists():
            results[f.stem] = {"status": "ok", "coverage": None}
    manifest = {
        "pool": pool,
        "n_files": len(files),
        "n_ok": sum(1 for r in results.values() if r["status"] == "ok"),
        "seeds": results,
    }
    manifest_path.write_text(json.dumps(manifest, indent=1, ensure_ascii=False))
    return manifest


def load_feature_matrix(feature_dir: Path, stem: str) -> pd.DataFrame:
    return pd.read_parquet(feature_dir / f"{stem}.parquet")


def load_features(feature_dir: Path, seed_names: list[str]) -> dict[str, pd.DataFrame]:
    """Load selected seed matrices once (callers slice per-stock columns)."""
    return {stem: load_feature_matrix(feature_dir, stem) for stem in seed_names}


def stock_frame(features: dict[str, pd.DataFrame], secid: str) -> pd.DataFrame:
    """Feature frame for one stock: dates x n_features, columns = seed stems."""
    cols = {}
    for stem, F in features.items():
        cols[stem] = F[secid] if secid in F.columns else pd.Series(
            np.nan, index=F.index, dtype="float32")
    return pd.DataFrame(cols)
