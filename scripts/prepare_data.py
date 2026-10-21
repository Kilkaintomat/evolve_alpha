#!/usr/bin/env python
"""Prepare a consistent local panel from the shipped historical source, without network."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def prepare(source: Path, out: Path, force: bool = False, *, contour="daily", append=False) -> None:
    import pandas as pd
    from foundation.data_schema import derive_price_features
    from foundation.panel_contract import (harmonize_legacy_iss, check_units, write_certificate,
                                           verify_certificate, preserve_history, sha256)
    if source.resolve() == out.resolve():
        raise ValueError("source and output must differ; historical inputs are immutable")
    parts = {part: pd.read_parquet(source / f"{part}.parquet") for part in ("train", "val", "test")}
    hashes = {part: hashlib.sha256((source / f"{part}.parquet").read_bytes()).hexdigest() for part in parts}
    legacy_contract = source / "split_units.json"
    if legacy_contract.exists():
        record = json.loads(legacy_contract.read_text())
        if record.get("contour") != contour or record.get("parts") != hashes:
            raise ValueError("source split_units certificate does not match contour/files")
    signature = {"schema_version": 4, "source_sha256": hashes, "contour": contour,
                 "builder_sha256": sha256(Path(__file__)),
                 "derivation_sha256": {name: sha256(ROOT / "src/foundation" / name)
                                       for name in ("data_schema.py", "panel_contract.py")}}
    meta_path = out / "BUILD.json"
    if meta_path.exists() and not force and not append:
        meta = json.loads(meta_path.read_text())
        if all(meta.get(k) == v for k, v in signature.items()) and all((out / f"{p}.parquet").exists() for p in parts):
            verify_certificate(out, contour=contour, required=True)
            print(f"panel already prepared: {out}")
            return
        raise ValueError(f"{out} differs from this source/code; use --force to rebuild")
    if out.exists() and any(out.iterdir()) and not force and not append:
        raise ValueError(f"{out} is not empty; choose a new directory or use --force")
    source_panel = pd.concat(parts.values())
    if contour == "intraday_hour" and "iss_split_factor" in source_panel:
        import numpy as np
        if "shares_factor" not in source_panel or not np.allclose(source_panel.shares_factor, source_panel.iss_split_factor):
            raise ValueError("hourly source has mixed units; rebuild its open-to-open returns with the hourly data builder first")
    full = harmonize_legacy_iss(source_panel)
    if legacy_contract.exists() and contour == "intraday_hour":
        # Exp44 canonical panels round turnover to 14 decimals. On tiny trades
        # that can exceed a relative identity tolerance; only undo certified rounding.
        import numpy as np
        precision = record.get("precision", {})
        if all(k in precision for k in ("price_decimals", "volume_decimals", "turnover_decimals", "cap_decimals")):
            left, right = full.cap * full.turnover, full.close * full.volume
            bound = (full.cap.abs() * .5 * 10 ** -precision["turnover_decimals"]
                     + full.turnover.abs() * .5 * 10 ** -precision["cap_decimals"]
                     + full.close.abs() * .5 * 10 ** -precision["volume_decimals"]
                     + full.volume.abs() * .5 * 10 ** -precision["price_decimals"])
            valid = left.notna() & right.notna()
            if ((left - right).abs()[valid] > bound[valid] + 1e-6 * right[valid].abs() + 1e-6).any():
                raise ValueError("hourly cap/turnover mismatch exceeds certified rounding precision")
            full.loc[valid & full.cap.gt(0), "turnover"] = (right / full.cap)[valid & full.cap.gt(0)]
    if contour == "daily":
        full = derive_price_features(full)
    else:
        # Hourly returns have an open-to-open convention supplied by their builder.
        # Applying the daily close-to-close formula here would change execution timing.
        from foundation.data_schema import validate_panel
        validate_panel(full, required=("ret", "adj_close"), contour=contour)
    check_units(full, contour=contour)
    if append:
        verify_certificate(out, contour=contour, required=True)
        for part, frame in parts.items():
            preserve_history(pd.read_parquet(out / f"{part}.parquet"), full.loc[frame.index])
    out.mkdir(parents=True, exist_ok=True)
    for part, frame in parts.items():
        dest = out / f"{part}.parquet"
        temp = dest.with_suffix(".parquet.tmp")
        full.loc[frame.index].to_parquet(temp)
        temp.replace(dest)
    write_certificate(out, contour=contour)
    signature.update(source=str(source), note="consistent price/dividend/volume units; new experiment required for corrected data")
    if legacy_contract.exists():
        signature["source_contract"] = json.loads(legacy_contract.read_text())
    meta_path.write_text(json.dumps(signature, indent=2, ensure_ascii=False) + "\n")
    print(f"panel prepared: {out}; train/val/test boundaries preserved")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source", type=Path, default=ROOT / "data/panel_iss_last")
    ap.add_argument("--out", type=Path, default=ROOT / "data/panel_ready_v2")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--append", action="store_true", help="extend a certified panel without revising any historical row")
    ap.add_argument("--contour", choices=("daily", "intraday_hour"), default="daily")
    a = ap.parse_args()
    try:
        if a.force and a.append:
            raise ValueError("--force and --append are mutually exclusive")
        prepare(a.source, a.out, a.force, contour=a.contour, append=a.append)
    except (ValueError, OSError) as exc:
        raise SystemExit(str(exc))


if __name__ == "__main__":
    main()
