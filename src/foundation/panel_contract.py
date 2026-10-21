"""Price-unit invariants and immutable panel certificates, adapted from Exp44.

No arbitrary price normalization: the existing ISS continuous units are preserved.
Only the explicitly identified legacy ISS/source-unit mismatch is repaired.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

VERSION = 1
MANIFEST = "panel_contract.json"
PARTS = ("train", "val", "test")


def sha256(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def harmonize_legacy_iss(panel):
    """Repair the shipped ISS builder's mixed basis, once, on the whole history.

    Prices and volume already use F=iss_split_factor, but dividends still use
    S=shares_factor. The old cap/turnover construction embeds the terminal S
    instead of terminal F (the shares.csv snapshot is expressed in current shares).
    Setting shares_factor=F makes this conversion idempotent.
    """
    if "iss_split_factor" not in panel:
        return panel.copy()
    out = panel.sort_index().copy()
    for col in ("shares_factor", "iss_split_factor"):
        if col not in out or not np.isfinite(out[col]).all() or (out[col] <= 0).any():
            raise ValueError(f"legacy ISS panel: {col} must contain positive finite factors")
    old, new = out.shares_factor, out.iss_split_factor
    old_last = old.groupby(level="secid").transform("last")
    new_last = new.groupby(level="secid").transform("last")
    out["dividend"] = out.dividend * new / old
    if "cap" in out:
        out["cap"] = out.cap * old_last / new_last
    if "turnover" in out:
        out["turnover"] = out.turnover * new_last / old_last
    out["shares_factor"] = new
    return out


def check_units(panel, *, contour="daily"):
    """Check independent accounting identities, not just the derived return series."""
    from foundation.data_schema import validate_panel
    validate_panel(panel, contour=contour)
    if {"shares_factor", "iss_split_factor"} <= set(panel):
        if not np.allclose(panel.shares_factor, panel.iss_split_factor, equal_nan=False):
            raise ValueError("mixed source/ISS units: rebuild with scripts/prepare_data.py")
    checks = []
    if {"value", "vwap", "volume"} <= set(panel):
        checks.append(("value = vwap * volume", panel.value, panel.vwap * panel.volume))
    if {"cap", "close", "volume", "turnover"} <= set(panel):
        checks.append(("cap * turnover = close * volume", panel.cap * panel.turnover,
                       panel.close * panel.volume))
    for label, left, right in checks:
        valid = left.notna() & right.notna() & (left > 0) & (right > 0)
        bad = valid & ~np.isclose(left, right, rtol=1e-6, atol=1e-6)
        if bad.any():
            raise ValueError(f"inconsistent units ({label}) at {bad[bad].index[0]}")


def certificate(root, *, contour):
    root = Path(root)
    record = {"version": VERSION, "contour": contour, "timezone": "Europe/Moscow",
            "price_units": "continuous; prices/dividends share a basis; reciprocal volume",
            "parts": {p: sha256(root / f"{p}.parquet") for p in PARTS if (root / f"{p}.parquet").exists()}}
    if (root / "nhf_columns.json").exists():
        record["nhf_metadata_sha256"] = sha256(root / "nhf_columns.json")
    return record


def write_certificate(root, *, contour="daily"):
    root = Path(root)
    for p in PARTS:
        if (root / f"{p}.parquet").exists():
            check_units(pd.read_parquet(root / f"{p}.parquet"), contour=contour)
    record = certificate(root, contour=contour)
    (root / MANIFEST).write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n")
    return record


def verify_certificate(root, *, contour=None, required=False):
    root = Path(root)
    path = root / MANIFEST
    if not path.exists():
        if required:
            raise ValueError(f"{path} missing; prepare/certify the panel before launch")
        return None
    record = json.loads(path.read_text())
    if record.get("version") != VERSION:
        raise ValueError("unsupported panel contract; prepare a new panel")
    if contour is not None and record["contour"] != contour:
        raise ValueError(f"panel contour {record['contour']} != {contour}")
    actual = certificate(root, contour=record["contour"])
    if record != actual:
        raise ValueError("certified panel changed; use a new panel and experiment number")
    return record


def preserve_history(previous, replacement):
    """An append must retain every old key/value; a correction needs a new directory."""
    if len(previous.index.difference(replacement.index)):
        raise ValueError("append removed historical rows; use a new output directory")
    try:
        pd.testing.assert_frame_equal(previous.sort_index(), replacement.loc[previous.index].sort_index(),
                                      check_exact=True, check_freq=False)
    except AssertionError as exc:
        raise ValueError("append revised history or units; use a new output directory") from exc
