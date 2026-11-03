"""Explicit adapters for existing result formats (optional dependencies only)."""

import fnmatch
import hashlib
import json
import math
from pathlib import Path
import re

from .metrics import enrich_series


def load_financial_report(path, pattern="*", limit=None):
    """Read curves from the financial_alphas_20261102 replay format.

    pandas plus a parquet engine are needed only for this adapter. The original
    ledger stores FULL traded notional / previous NAV; no factor-of-two change
    is applied. One curve becomes one entity, retaining its period and scenario.
    No portfolio curve is inferred by averaging independently rebalanced alphas.
    ``limit`` truncates a deterministic filename ordering and is reported in the
    returned run config. An unmatched pattern or malformed curve is an error.
    """
    root = Path(path).expanduser().resolve(strict=True)
    if not root.is_dir():
        raise ValueError("report path must be a directory")
    if not isinstance(pattern, str) or not pattern or "/" in pattern or "\\" in pattern:
        raise ValueError("pattern must match curve filenames, without path separators")
    if limit is not None and (isinstance(limit, bool) or not isinstance(limit, int) or limit <= 0):
        raise ValueError("limit must be a positive integer")
    protocol_path = root / "protocol.json"
    curves_dir = root / "curves"
    if protocol_path.resolve().parent != root or curves_dir.resolve().parent != root:
        raise ValueError("report protocol and curves must stay inside the report directory")
    if not protocol_path.is_file() or not curves_dir.is_dir():
        raise ValueError("financial report requires protocol.json and curves/")
    protocol_bytes = protocol_path.read_bytes()
    protocol = json.loads(protocol_bytes)
    if not isinstance(protocol, dict) or not isinstance(protocol.get("periods"), dict):
        raise ValueError("financial report protocol must define periods")
    # Recognize this execution convention explicitly; other engines need their
    # own adapter because their similarly named turnover may be half-turnover.
    timing = str(protocol.get("timing", ""))
    execution = str(protocol.get("execution", ""))
    if "next-session-open" not in timing or "self-financing cash ledger" not in execution:
        raise ValueError("unsupported report protocol; expected financial next-session-open cash ledger")
    periods = sorted(protocol["periods"], key=len, reverse=True)
    filename_re = re.compile(r"^top(?P<universe>\d+)_(?P<signal>.+)_(?P<period>" +
                             "|".join(re.escape(p) for p in periods) +
                             r")(?:_(?P<scenario>.+))?$" )
    candidates = sorted(p for p in curves_dir.iterdir()
                        if p.suffix == ".parquet" and fnmatch.fnmatchcase(p.name, pattern))
    if not candidates:
        raise ValueError("no parquet curves match {!r}".format(pattern))
    selected = candidates[:limit] if limit is not None else candidates
    try:
        import pandas as pd
    except ImportError as exc:
        raise RuntimeError("financial report import requires pandas and a parquet engine (pyarrow)") from exc
    entities = []
    required = {"net", "equity", "turnover", "gross_returns", "fees", "borrow"}
    for source in selected:
        if source.resolve().parent != curves_dir.resolve() or not source.is_file():
            raise ValueError("curve must be a file inside curves/: {}".format(source.name))
        match = filename_re.fullmatch(source.stem)
        if not match:
            raise ValueError("cannot identify signal/period/scenario from {}".format(source.name))
        try:
            frame = pd.read_parquet(source)
        except ImportError as exc:
            raise RuntimeError("financial report import requires a parquet engine (pyarrow)") from exc
        if not required.issubset(frame.columns):
            raise ValueError("{} missing columns: {}".format(source.name, sorted(required - set(frame.columns))))
        if frame.empty:
            raise ValueError("{} contains no observations".format(source.name))
        if not isinstance(frame.index, pd.DatetimeIndex) or frame.index.hasnans:
            raise ValueError("{} must have a valid datetime index".format(source.name))
        if not frame.columns.is_unique:
            raise ValueError("{} has duplicate columns".format(source.name))
        rows = []
        for time, values in frame.iterrows():
            row = {
                "time": time.isoformat(),
                "net_return": float(values["net"]),
                "turnover": float(values["turnover"]),
                "gross_return": float(values["gross_returns"]),
                "cost": float(values["fees"]) + float(values["borrow"]),
                "fees": float(values["fees"]),
                "borrow": float(values["borrow"]),
            }
            for column in frame.columns:
                if column not in required:
                    value = values[column]
                    if isinstance(value, bool) or getattr(value, "dtype", None) == "bool":
                        row[str(column)] = float(bool(value))
                    else:
                        row[str(column)] = None if pd.isna(value) else float(value)
            if not math.isclose(row["net_return"], row["gross_return"] - row["cost"], rel_tol=1e-7, abs_tol=1e-9):
                raise ValueError("{} has inconsistent net/gross/cost accounting at {}".format(source.name, row["time"]))
            rows.append(row)
        # Validate the normalized stream and check the ledger's initial capital
        # really was one, rather than silently changing its money convention.
        enriched = enrich_series(rows, initial_capital=1.0)
        for computed, original in zip(enriched, frame["equity"]):
            if not math.isfinite(float(original)) or not math.isclose(computed["equity"], float(original), rel_tol=1e-7, abs_tol=1e-9):
                raise ValueError("{} has inconsistent source equity".format(source.name))
        parsed = match.groupdict()
        signal, period = parsed["signal"], parsed["period"]
        scenario = parsed["scenario"] or "base"
        entities.append({
            "id": source.stem,
            "label": "{} · top{} · {} · {}".format(signal, parsed["universe"], period, scenario),
            "kind": "alpha",
            "metadata": {
                "signal": signal,
                "universe": int(parsed["universe"]),
                "period": period,
                "period_bounds": protocol["periods"][period],
                "scenario": scenario,
                "formula": protocol.get("formulas", {}).get(signal),
                "composite_components": protocol.get("composites", {}).get(signal),
                "source_file": "curves/" + source.name,
                "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
                "turnover_convention": "full_bought_plus_sold_over_previous_nav",
                "series": [
                    {"key": key, "label": label, "unit": "percent"}
                    for key, label in [
                        ("gross_exposure", "Валовая экспозиция"),
                        ("net_exposure", "Чистая экспозиция"),
                        ("beta_exposure", "Бета-экспозиция"),
                        ("cost", "Издержки / предыдущий NAV"),
                        ("fees", "Комиссии / предыдущий NAV"),
                        ("borrow", "Заём / предыдущий NAV"),
                    ]
                    if key in rows[0]
                ],
            },
            "rows": rows,
        })
    config = {
        "name": "Imported: " + root.name,
        "engine": "financial-report-import",
        "initial_capital": 1.0,
        "periods_per_year": 252,
        "protocol_id": "financial-alphas-20261102/open-next-session/full-turnover/v1",
        "source_report": str(root),
        "source_protocol": protocol,
        "source_protocol_sha256": hashlib.sha256(protocol_bytes).hexdigest(),
        "import": {"pattern": pattern, "matched_count": len(candidates),
                   "imported_count": len(entities), "limit": limit},
    }
    return config, entities
