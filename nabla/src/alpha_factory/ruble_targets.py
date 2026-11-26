"""Size portfolio RUB targets from known minute closes before share execution."""
from copy import deepcopy
from decimal import Decimal
from fractions import Fraction
from importlib.metadata import version
from pathlib import Path
import runpy
from shutil import copyfile

import numpy as np
import pandas as pd

from . import calendar_targets, target_shares, target_weights
from .cli import read_json, resolve, sha256
from .data.common import write_json

SCHEMA = "target-rub-v1"
COLUMNS = [*target_shares.COLUMNS[:-1], "target_rub"]


def amount(value):
    if isinstance(value, bool) or not isinstance(value, (int, float, np.integer, np.floating, Decimal)):
        raise ValueError("target_rub must be a finite numeric RUB amount")
    number = Decimal(str(value))
    if not number.is_finite():
        raise ValueError("target_rub must be finite")
    return number


def size_targets(targets, bars, lots, max_price_age_minutes=0):
    """Return a complete share snapshot and the observed prices used for sizing."""
    if type(max_price_age_minutes) is not int or max_price_age_minutes < 0:
        raise ValueError("Expected nonnegative max_price_age_minutes")
    if list(targets) != COLUMNS or targets.isna().any().any():
        raise ValueError("Expected complete columns: " + ", ".join(COLUMNS))
    for clock in ("decision_at", "valid_until"):
        target_weights.check_clock(targets[clock])
    targets = targets.reset_index(drop=True)
    # Validate the original exposure, even if two different amounts round to the same lot.
    if targets.drop_duplicates().duplicated(["decision_id", "symbol"]).any():
        raise ValueError("Conflicting ruble targets for the same decision and symbol")

    priced = targets[["symbol", "decision_at"]].copy()
    priced["lookup_at"] = priced.decision_at.astype("datetime64[ns, UTC]")
    prices = bars[["symbol", "bar_end", "close"]].rename(columns={"bar_end": "price_at", "close": "price_rub"})
    priced["symbol"] = priced.symbol.astype(object)
    prices["symbol"] = prices.symbol.astype(object)
    # An unmatched leg must not coerce another leg's int64 price to float.
    if pd.api.types.is_integer_dtype(prices.price_rub):
        dtype = "UInt64" if pd.api.types.is_unsigned_integer_dtype(prices.price_rub) else "Int64"
        prices["price_rub"] = prices.price_rub.astype(dtype)
    prices["price_at"] = prices.price_at.astype("datetime64[ns, UTC]")
    # Restore packet order after the as-of join; schedule() checks its contract.
    joined = pd.merge_asof(
        priced.reset_index(names="row").sort_values("lookup_at"), prices.sort_values("price_at"),
        left_on="lookup_at", right_on="price_at", by="symbol", direction="backward",
        tolerance=pd.Timedelta(minutes=max_price_age_minutes),
    ).sort_values("row").reset_index(drop=True)
    quantities = []
    for row, raw_amount in zip(joined.itertuples(), targets.target_rub, strict=True):
        rub = amount(raw_amount)
        lot = lots.get(row.symbol)
        if lot is None:
            raise ValueError(f"Unknown instrument: {row.symbol}")
        shares = 0
        if rub:
            if pd.isna(row.price_at):
                raise ValueError(f"No eligible close for {row.symbol} at {row.decision_at}")
            price = Fraction(str(row.price_rub))
            shares = int(Fraction(rub) / (price * lot)) * lot
            if not -(2**63) <= shares < 2**63:
                raise ValueError("Sized target exceeds int64 shares")
        quantities.append(shares)
    signals = targets.drop(columns="target_rub").assign(target_shares=pd.Series(quantities, dtype="int64"))
    target_shares.schedule(signals, lots)
    audit = targets.assign(price_at=joined.price_at, price_rub=joined.price_rub,
                           lot_size=targets.symbol.map(lots), target_shares=signals.target_shares)
    return signals, audit


def run(args):
    out = resolve(args.output)
    out.mkdir(parents=True, exist_ok=False)
    # Preserve the existing evaluate bundle format and its evaluator source fingerprint.
    sources = [Path(module.__file__) for module in (target_shares, calendar_targets, target_weights)]
    meta = {"stage": "generate", "status": "running", "schema": target_shares.SCHEMA,
            "evaluator": target_shares.EVALUATOR, "input_schema": SCHEMA,
            "sources": {p.name: sha256(p) for p in sources},
            "sizing_sha256": sha256(Path(__file__)), "max_price_age_minutes": args.max_price_age_minutes,
            "versions": {n: version(n) for n in ("numpy", "pandas", "pyarrow")}}
    write_json(out / "manifest.json", meta)
    try:
        config = read_json(resolve(args.config))
        target_shares.execution_calendar(config)
        bars_file = resolve(args.bars)
        meta.update(config=config, bars_sha256=sha256(bars_file))
        bars = target_weights.market(bars_file, config)
        rub_file = out / "ruble-targets.parquet"
        if args.targets:
            copyfile(resolve(args.targets), rub_file)
            targets = pd.read_parquet(rub_file)
        else:
            candidate = out / "candidate.py"
            copyfile(resolve(args.strategy), candidate)
            generate = runpy.run_path(str(candidate))["generate"]
            targets = generate(bars.copy(), list(config["lot_sizes"]), deepcopy(config["parameters"]))
            targets.to_parquet(rub_file, index=False)
        signals, audit = size_targets(targets, bars, config["lot_sizes"], args.max_price_age_minutes)
        audit.to_parquet(out / "sizing.parquet", index=False)
        signals.to_parquet(out / "signals.parquet", index=False)
        if sha256(bars_file) != meta["bars_sha256"]:
            raise ValueError("Market data changed during sizing")
        meta["artifacts"] = {p.name: sha256(p) for p in sorted(out.iterdir()) if p.name != "manifest.json"}
        meta["status"] = "complete"
    except Exception as error:
        meta.update(status="failed", error=str(error))
        raise
    finally:
        write_json(out / "manifest.json", meta)
    print(out / "manifest.json")
    return 0
