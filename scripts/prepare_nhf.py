#!/usr/bin/env python
"""Join completed NHF windows to a certified hourly panel, preserving its partitions."""
import argparse
import io
import json
from pathlib import Path
import sys
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def prepare(panel, archive_path, out):
    import pandas as pd
    from foundation.panel_contract import verify_certificate, write_certificate, sha256
    verify_certificate(panel, contour="intraday_hour", required=True)
    if out.exists() and any(out.iterdir()):
        raise ValueError(f"{out} is not empty; choose a new directory to preserve old data")
    with tarfile.open(archive_path) as archive:
        meta = json.load(archive.extractfile("nhf_columns.json"))
        catalog = json.loads((ROOT / "configs/nhf_features.json").read_text())
        unknown = set(meta["columns"]) - set(catalog)
        if unknown:
            raise ValueError(f"NHF features without an audited description: {sorted(unknown)}")
        meta["descriptions"] = {c: catalog[c] for c in meta["columns"]}
        meta["panel_source"] = str(panel)
        meta["archive_sha256"] = sha256(archive_path)
        meta["joined_coverage"] = {}
        # One partition at a time avoids keeping the entire enlarged panel in memory.
        out.mkdir(parents=True, exist_ok=True)
        for part in ("train", "val", "test"):
            frame = pd.read_parquet(panel / f"{part}.parquet")
            if any(c.startswith("nhf_") for c in frame):
                raise ValueError("input already has NHF columns; start from the base hourly panel")
            extras = {}
            for col in meta["columns"]:
                wide = pd.read_parquet(io.BytesIO(archive.extractfile(col + ".parquet").read()))
                extras[col] = wide.stack(future_stack=True).reindex(frame.index)
            added = pd.DataFrame(extras, index=frame.index)
            meta["joined_coverage"][part] = added.notna().mean().to_dict()
            pd.concat([frame, added], axis=1).to_parquet(out / f"{part}.parquet")
        (out / "nhf_columns.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n")
        write_certificate(out, contour="intraday_hour")
    print(f"NHF panel: {out}; {len(meta['columns'])} features; unavailable values remain NaN")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    source = ap.add_mutually_exclusive_group(required=True)
    source.add_argument("--source", type=Path, help="local NHFData_data directory with trades/order_log/parquet")
    source.add_argument("--archive", type=Path, help="hourly features.tar from fetch_hourly_reference.py")
    ap.add_argument("--panel", type=Path, default=Path("data/panel_hourly_ready"))
    ap.add_argument("--out", type=Path, default=Path("data/panel_hourly_nhf"))
    ap.add_argument("--lag-minutes", type=int, default=30, help="publication delay after the 30min source window (local source only)")
    args = ap.parse_args()
    if args.source:
        from foundation.nhf import export_features
        with tempfile.NamedTemporaryFile(suffix=".tar") as tmp:
            export_features(args.source, tmp, lag_minutes=args.lag_minutes)
            tmp.flush()
            prepare(args.panel, Path(tmp.name), args.out)
    else:
        if args.lag_minutes != 30:
            ap.error("--lag-minutes applies to --source; archive already records its delay")
        prepare(args.panel, args.archive, args.out)


if __name__ == "__main__":
    main()
