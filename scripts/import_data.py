#!/usr/bin/env python
"""Import a user CSV/Parquet into a new certified panel and generate its run.yaml.

Run from the repository root; see docs/data.md and configs/import_daily.example.yaml.
Never rewrites an existing panel or infers missing market data/price adjustments.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import tempfile
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np
import pandas as pd
import yaml

from foundation.data_schema import derive_price_features, validate_panel
from foundation.panel_contract import check_units, sha256, write_certificate
from foundation.panel_loader import _EXPOSED_COLUMNS
from run_config import read_config, render

PERIODS = ("sim_start", "train_end", "val_start", "val_end", "test_start", "test_end")


def import_panel(spec_path: Path, out: Path, base_config: Path, seeds: str) -> Path:
    spec = yaml.safe_load(spec_path.read_text())
    keys = {"source", "columns", "multipliers", "timezone", "contour", "price_units",
            "ruonia_units", "returns", "periods"}
    if not isinstance(spec, dict) or set(spec) - keys:
        raise ValueError("import spec must be a mapping with only: " + ", ".join(sorted(keys)))
    for key in ("source", "timezone", "contour", "price_units", "ruonia_units", "returns", "periods"):
        if key not in spec:
            raise ValueError(f"import spec: missing {key}")
    contour = spec["contour"]
    if contour not in {"daily", "intraday_hour"}:
        raise ValueError("contour must be daily or intraday_hour")
    expected_returns = "derive_close_to_close" if contour == "daily" else "provided_open_to_open"
    if spec["price_units"] != "continuous" or spec["ruonia_units"] != "percent":
        raise ValueError("declare continuous price/dividend units and ruonia in percent after conversion")
    if spec["returns"] != expected_returns:
        raise ValueError(f"{contour}: returns must be {expected_returns}")
    ZoneInfo(spec["timezone"])
    if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_-]*", seeds):
        raise ValueError("seeds must be a pool name, not a path")
    from preflight import pool_files
    pool_files(seeds)
    source = Path(spec["source"]).resolve()
    out = out.resolve()
    if out.exists():
        raise ValueError(f"output already exists: {out}; choose a new panel version")
    source_hash = sha256(source)
    if source.suffix.lower() == ".csv":
        with source.open(newline="", encoding="utf-8-sig") as handle:
            header = next(csv.reader(handle))
        if len(header) != len(set(header)):
            raise ValueError("duplicate CSV column names")
        # Preserve string security identifiers, including leading zeroes.
        raw = pd.read_csv(source, dtype=str)
    elif source.suffix.lower() in {".parquet", ".pq"}:
        raw = pd.read_parquet(source)
        if isinstance(raw.index, pd.MultiIndex):
            raw = raw.reset_index()
    else:
        raise ValueError("source must be a CSV or Parquet file")
    mapping = spec.get("columns") or {}
    if not isinstance(mapping, dict) or set(mapping) - set(raw.columns):
        raise ValueError("columns maps existing source names to canonical names")
    raw = raw.rename(columns=mapping)
    if raw.columns.has_duplicates or not {"begin", "secid"} <= set(raw):
        raise ValueError("source requires unique columns, including begin and secid")
    forbidden = {"fwd_ret", "fwd_resid", "target", "future_ret", "iss_split_factor"} & set(raw)
    if forbidden:
        raise ValueError(f"remove future labels/legacy ISS units from user source: {sorted(forbidden)}")
    dates = pd.to_datetime(raw.pop("begin"), errors="raise", format="mixed")
    try:
        dates = dates.dt.tz_localize(spec["timezone"], ambiguous="raise", nonexistent="raise") if dates.dt.tz is None else dates
        dates = dates.dt.tz_convert("Europe/Moscow").dt.tz_localize(None)
    except (AttributeError, TypeError) as exc:
        raise ValueError("begin must use one consistent timezone; mixed offsets/formats are unsupported") from exc
    if raw.secid.isna().any():
        raise ValueError("secid must be non-null")
    raw["secid"] = raw.secid.astype(str).str.strip()
    raw["begin"] = dates
    panel = raw.set_index(["begin", "secid"]).sort_index()
    for col in panel:
        panel[col] = panel[col].fillna("").astype(str) if col == "sector" else pd.to_numeric(panel[col], errors="raise")
    multipliers = spec.get("multipliers") or {}
    if not isinstance(multipliers, dict):
        raise ValueError("multipliers must map numeric columns to positive unit conversion factors")
    for col, scale in multipliers.items():
        if col not in panel or col == "sector" or isinstance(scale, bool) or not isinstance(scale, (int, float)) or not np.isfinite(scale) or scale <= 0:
            raise ValueError(f"invalid multiplier for {col}")
        panel[col] *= scale
    required = set(_EXPOSED_COLUMNS) - ({"ret", "adj_close", "div_yield"} if contour == "daily" else set())
    validate_panel(panel, required=required, contour=contour, source=str(source))
    if not panel.div_covered.isin([0, 1]).all():
        raise ValueError("div_covered must be explicitly 0 or 1 on every row")
    if (panel.div_covered.eq(1) & panel.dividend.isna()).any():
        raise ValueError("known dividend coverage requires dividend=0 on non-payment bars, not NaN")
    if (panel.shares_factor.isna() | panel.shares_factor.le(0)).any():
        raise ValueError("shares_factor must be positive on every row")
    if (panel.cap.dropna() < 0).any() or (panel.turnover.dropna() < 0).any():
        raise ValueError("cap and turnover cannot be negative")
    # check_units checks positive pairs; additionally reject zero/nonzero mismatches.
    for left, right in ((panel.value, panel.vwap * panel.volume), (panel.cap * panel.turnover, panel.close * panel.volume)):
        valid = left.notna() & right.notna()
        if not np.isclose(left[valid], right[valid], rtol=1e-6, atol=1e-6).all():
            raise ValueError("inconsistent units: value/vwap/volume or cap/turnover/close")
    if contour == "daily":
        panel = derive_price_features(panel)
    check_units(panel, contour=contour)
    bounds = spec["periods"]
    if not isinstance(bounds, dict) or set(bounds) != set(PERIODS):
        raise ValueError("periods requires exactly: " + ", ".join(PERIODS))
    bounds = {k: str(v) for k, v in bounds.items()}
    for key, value in bounds.items():
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            raise ValueError(f"periods.{key}: use YYYY-MM-DD")
        pd.Timestamp(value)  # reject impossible dates
    config = yaml.safe_load(base_config.read_text())
    read_config(base_config)
    config.setdefault("data", {}).update(bounds, contour=contour, panel_dir=str(out),
                                         fit_exclude="", fit_exclude_embargo=0, extra_columns="")
    config["data"].pop("fitness_end", None)
    config["data"]["evaluation_end"] = ""
    config.setdefault("evolution", {}).update(seeds=seeds, init_from="")
    render(config)
    days = panel.index.get_level_values("begin").normalize()
    masks = {"train": days <= pd.Timestamp(bounds["train_end"]),
             "val": (days >= pd.Timestamp(bounds["val_start"])) & (days <= pd.Timestamp(bounds["val_end"])),
             "test": (days >= pd.Timestamp(bounds["test_start"])) & (days <= pd.Timestamp(bounds["test_end"]))}
    if not np.all(np.sum(list(masks.values()), axis=0) == 1):
        raise ValueError("periods leave source rows unassigned or overlapping; no rows are silently dropped")
    if any(not mask.any() for mask in masks.values()):
        raise ValueError("each of train, val and test must contain observations")
    if not (masks["train"] & (days >= pd.Timestamp(bounds["sim_start"]))).any():
        raise ValueError("no training observations at/after sim_start")
    if sha256(source) != source_hash:
        raise ValueError("source changed during import; retry from an immutable file")
    out.parent.mkdir(parents=True, exist_ok=True)
    lock = out.with_name(f".{out.name}.import.lock")
    lock.mkdir()  # concurrent importers must not publish over one another
    try:
        if out.exists():
            raise ValueError(f"output already exists: {out}")
        with tempfile.TemporaryDirectory(prefix=f".{out.name}.", dir=out.parent) as tmp:
            stage = Path(tmp)
            for part, mask in masks.items():
                panel.loc[mask].to_parquet(stage / f"{part}.parquet")
            write_certificate(stage, contour=contour)
            (stage / "run.yaml").write_text(yaml.safe_dump(config, allow_unicode=True, sort_keys=False))
            read_config(stage / "run.yaml")
            (stage / "BUILD.json").write_text(json.dumps({
                "builder": "scripts/import_data.py", "builder_sha256": sha256(Path(__file__)),
                "source_sha256": source_hash, "spec": spec, "rows": {p: int(m.sum()) for p, m in masks.items()},
                "base_config_sha256": sha256(base_config), "seeds": seeds,
            }, indent=2, ensure_ascii=False, default=str) + "\n")
            if out.exists():
                raise ValueError(f"output appeared during import: {out}")
            stage.rename(out)
    finally:
        lock.rmdir()
    return out / "run.yaml"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--spec", type=Path, required=True, help="YAML source, mapping, units and periods; paths relative to current directory")
    ap.add_argument("--out", type=Path, required=True, help="new panel directory; existing outputs are never overwritten")
    ap.add_argument("--base-config", type=Path, default=ROOT / "configs/runtime_smoke.yaml", help="run settings to copy; imported periods replace its data section values")
    ap.add_argument("--seeds", default="examples", help="existing pool name under src/seed_pools; default: examples")
    a = ap.parse_args()
    try:
        config = import_panel(a.spec, a.out, a.base_config, a.seeds)
    except (ValueError, TypeError, KeyError, OSError) as exc:
        ap.exit(1, f"import failed: {exc}\n")
    print(f"panel imported; run config: {config}\nNext: .venv/bin/python scripts/preflight.py --config {config} --evaluate")


if __name__ == "__main__":
    main()
