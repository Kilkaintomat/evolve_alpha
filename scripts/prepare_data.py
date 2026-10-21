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


def prepare(source: Path, out: Path, force: bool = False) -> None:
    import pandas as pd
    from foundation.data_schema import derive_price_features
    if source.resolve() == out.resolve():
        raise ValueError("source and output must differ; historical inputs are immutable")
    parts = {part: pd.read_parquet(source / f"{part}.parquet") for part in ("train", "val", "test")}
    hashes = {part: hashlib.sha256((source / f"{part}.parquet").read_bytes()).hexdigest() for part in parts}
    signature = {"schema_version": 2, "source_sha256": hashes,
                 "derivation_sha256": hashlib.sha256((ROOT / "src/foundation/data_schema.py").read_bytes()).hexdigest()}
    meta_path = out / "BUILD.json"
    if meta_path.exists() and not force:
        meta = json.loads(meta_path.read_text())
        if all(meta.get(k) == v for k, v in signature.items()) and all((out / f"{p}.parquet").exists() for p in parts):
            print(f"panel already prepared: {out}")
            return
        raise ValueError(f"{out} differs from this source/code; use --force to rebuild")
    if out.exists() and any(out.iterdir()) and not force:
        raise ValueError(f"{out} is not empty; choose a new directory or use --force")
    full = derive_price_features(pd.concat(parts.values()))
    out.mkdir(parents=True, exist_ok=True)
    for part, frame in parts.items():
        dest = out / f"{part}.parquet"
        temp = dest.with_suffix(".parquet.tmp")
        full.loc[frame.index].to_parquet(temp)
        temp.replace(dest)
    signature.update(source=str(source), note="ret/adj_close/div_yield derived causally; not bitwise comparable to legacy panel")
    meta_path.write_text(json.dumps(signature, indent=2, ensure_ascii=False) + "\n")
    print(f"panel prepared: {out}; train/val/test boundaries preserved")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source", type=Path, default=ROOT / "data/panel_iss_last")
    ap.add_argument("--out", type=Path, default=ROOT / "data/panel_ready")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    try:
        prepare(a.source, a.out, a.force)
    except (ValueError, OSError) as exc:
        raise SystemExit(str(exc))


if __name__ == "__main__":
    main()
