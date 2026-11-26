"""Minute-close target evaluation on dated execution sessions."""
from copy import deepcopy
from pathlib import Path
import importlib.metadata
import math
import runpy

import pandas as pd

from . import target_weights as v1
from .cli import read_json, resolve, sha256
from .data.common import write_json

SCHEMA = "target-weights-v2"
EVALUATOR = "minute-close-targets-v2"
COLUMNS = ["decision_at", "valid_until", "symbol", "weight"]


def calendar(config):
    if (config["schema"], config["evaluator"]) != (SCHEMA, EVALUATOR):
        raise ValueError("Expected target-weights-v2 and minute-close-targets-v2")
    v1.validate_config(dict(config, schema=v1.SCHEMA, evaluator=v1.EVALUATOR))
    intervals = []
    for segment in config["sessions"]:
        start, end = (pd.Timestamp(segment[key]) for key in ("open", "close"))
        for timestamp in (start, end):
            if pd.isna(timestamp) or timestamp.tzinfo is None or timestamp != timestamp.floor("min"):
                raise ValueError("Session boundaries need whole minutes and a timezone")
        if start >= end or (intervals and start < intervals[-1].right):
            raise ValueError("Execution sessions must be ordered and disjoint")
        intervals.append(pd.Interval(start.tz_convert("UTC"), end.tz_convert("UTC"), closed="right"))
    if not intervals:
        raise ValueError("Expected at least one dated execution session")
    return pd.IntervalIndex(intervals)


def schedule(signals, symbols):
    if list(signals) != COLUMNS:
        raise ValueError("Expected decision_at, valid_until, symbol, weight")
    for column in ("decision_at", "valid_until"):
        v1.check_clock(signals[column])
    if (not signals.decision_at.is_monotonic_increasing or signals.isna().any().any()
            or signals.duplicated(["decision_at", "symbol"]).any() or not v1.numerical(signals.weight)):
        raise ValueError("Invalid or unordered decisions")
    result = {}
    for when, group in signals.groupby("decision_at", sort=False):
        if (set(group.symbol) != set(symbols) or group.weight.abs().sum() > 1 + 1e-12
                or group.valid_until.nunique() != 1):
            raise ValueError("Expected a complete portfolio, gross weight <= 1 and one deadline")
        result[when] = (group.valid_until.iloc[0], dict(zip(group.symbol, group.weight, strict=True)))
    return result


def simulate(bars, signals, config):
    sessions = calendar(config)
    lots = config["lot_sizes"]
    decisions = schedule(signals, lots)
    bars_at = bars.groupby("bar_end").indices
    horizon = max(bars.bar_end.max(), max(decisions, default=bars.bar_end.max()))
    deadlines = {end for when, (end, _) in decisions.items() if when <= end <= horizon}
    timeline = sorted(set(bars_at) | set(decisions) | deadlines)
    tradable = sessions.get_indexer(pd.to_datetime(timeline, utc=True)) >= 0
    # Keep one timezone in output Parquet, including signals between market bars.
    timeline = [stamp.tz_convert(bars.bar_end.dt.tz) for stamp in timeline]
    cash = config["initial_cash"]
    holdings = dict.fromkeys(lots, 0)
    targets = holdings.copy()
    prices = {}
    trades, account, inventory, audit = [], [], [], []
    active = None
    previous_weights = None
    for now, allowed in zip(timeline, tradable, strict=True):
        if now in bars_at:
            for bar in bars.iloc[bars_at[now]].itertuples():
                symbol = bar.symbol
                prices[symbol] = bar.close
                if active is None or not allowed:
                    continue
                remaining = targets[symbol] - holdings[symbol]
                capacity = math.floor(bar.volume * config["participation"] / lots[symbol]) * lots[symbol]
                quantity = max(-capacity, min(capacity, remaining))
                if quantity:
                    fee = abs(quantity) * bar.close * config["fee_bps"] / 10000
                    cash -= quantity * bar.close + fee
                    holdings[symbol] += quantity
                    trades.append((now, active, symbol, quantity, bar.close, fee))
        equity = cash + sum(holdings[s] * price for s, price in prices.items())
        if active is not None:
            expiry = decisions[active][0]
            if holdings == targets:
                audit.append((active, expiry, now, "filled"))
                active = None
            elif now == expiry or now in decisions:
                reason = "expired" if now == expiry else "replaced"
                audit.append((active, expiry, now, reason))
                active = None
                if reason == "expired":
                    targets = holdings.copy()
                    previous_weights = None
        if now in decisions:
            expiry, weights = decisions[now]
            if expiry <= now:
                targets = holdings.copy()
                previous_weights = None
                audit.append((now, expiry, now, "expired"))
            else:
                if previous_weights != weights:
                    if set(prices) != set(lots) or equity <= 0:
                        raise ValueError("Sizing requires a known close for each symbol and positive equity")
                    targets = {s: math.trunc(weights[s] * equity / (prices[s] * lot)) * lot
                               for s, lot in lots.items()}
                previous_weights = weights
                if holdings == targets:
                    audit.append((now, expiry, now, "filled"))
                else:
                    active = now
        account.append((now, cash, equity))
        inventory.extend((now, s, holdings[s], targets[s]) for s in lots)
    if active is not None:
        audit.append((active, decisions[active][0], horizon, "pending_at_end"))
    return {
        "fills": pd.DataFrame(trades, columns=["bar_end", "decision_at", "symbol", "shares", "price", "fee"]),
        "account": pd.DataFrame(account, columns=["as_of", "cash", "equity"]),
        "positions": pd.DataFrame(inventory, columns=["as_of", "symbol", "shares", "target_shares"]),
        "decisions": pd.DataFrame(audit, columns=["decision_at", "valid_until", "as_of", "status"]),
    }


def run(args):
    output = resolve(args.output)
    output.mkdir(parents=True, exist_ok=False)
    sources = {p.name: sha256(p) for p in (Path(__file__), Path(v1.__file__))}
    meta = {"schema": SCHEMA, "evaluator": EVALUATOR, "stage": args.operation, "status": "running",
            "sources": sources, "versions": {p: importlib.metadata.version(p) for p in ("pandas", "pyarrow", "numpy")}}
    write_json(output / "manifest.json", meta)
    try:
        path = resolve(args.bars)
        meta["bars_sha256"] = sha256(path)
        if args.operation == "generate":
            config = read_json(resolve(args.config))
        else:
            bundle = resolve(args.bundle)
            original = read_json(bundle / "manifest.json")
            for key in ("bars_sha256", "sources", "versions", "schema", "evaluator"):
                if original[key] != meta[key]:
                    raise ValueError(f"Incompatible bundle: {key}")
            if (original["stage"], original["status"]) != ("generate", "complete"):
                raise ValueError("Expected complete generation bundle")
            config = original["config"]
            meta["generation_manifest"] = sha256(bundle / "manifest.json")
        calendar(config)
        meta["config"] = config
        bars = v1.market(path, config)
        meta["market_source"] = str(bars.attrs.get("market_source", "Локальный Parquet"))
        if args.operation == "generate":
            candidate = output / "candidate.py"
            candidate.write_bytes(resolve(args.strategy).read_bytes())
            generate = runpy.run_path(str(candidate))["generate"]
            signals = generate(bars.copy(), list(config["lot_sizes"]), deepcopy(config["parameters"]))
            schedule(signals, config["lot_sizes"])
            signals.to_parquet(output / "signals.parquet", index=False)
        else:
            signal_path = bundle / "signals.parquet"
            if sha256(signal_path) != original["artifacts"]["signals.parquet"]:
                raise ValueError("Signal artifact modified")
            signals = pd.read_parquet(signal_path)
            if sha256(signal_path) != original["artifacts"]["signals.parquet"]:
                raise ValueError("Signal artifact changed during read")
            tables = simulate(bars, signals, config)
            for name, table in tables.items():
                table.to_parquet(output / (name + ".parquet"), index=False)
            equity = tables["account"].equity
            outcomes = tables["decisions"].status.value_counts().to_dict()
            metrics = {"initial_cash": config["initial_cash"], "final_equity": equity.iloc[-1],
                       "net_pnl": equity.iloc[-1] - config["initial_cash"], "fills": len(tables["fills"]),
                       "fees": float(tables["fills"].fee.sum()), "decision_outcomes": outcomes,
                       "max_drawdown_pct": float((1 - equity / equity.cummax()).max() * 100)}
            write_json(output / "performance.json", metrics)
            (output / "report.md").write_text(
                f"# Минутные целевые доли с календарём\n\n{meta['market_source']}. "
                f"Свечи с {bars.bar_end.min()} по {bars.bar_end.max()}.\n\n"
                f"PnL после комиссий {metrics['net_pnl']:,.2f} ₽. Комиссии {metrics['fees']:,.2f} ₽. "
                f"Исполнений {metrics['fills']}. Максимальная просадка {metrics['max_drawdown_pct']:.3f}%.\n\n"
                f"Истекло решений {outcomes.get('expired', 0)}, ожидают исполнения в конце истории "
                f"{outcomes.get('pending_at_end', 0)}. [Решения](decisions.parquet) · [Исполнения](fills.parquet) · "
                "[Позиции](positions.parquet) · [Счёт](account.parquet)\n", encoding="utf-8")
        if sha256(path) != meta["bars_sha256"]:
            raise ValueError("Market data changed during run")
        meta["artifacts"] = {p.name: sha256(p) for p in sorted(output.iterdir()) if p.name != "manifest.json"}
        meta["status"] = "complete"
    except Exception as error:
        meta.update(status="failed", error=str(error))
        raise
    finally:
        write_json(output / "manifest.json", meta)
    print(output / "manifest.json")
    return 0
