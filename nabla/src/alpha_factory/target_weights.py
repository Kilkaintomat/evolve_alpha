"""Research-only minute close execution for complete snapshots of target weights."""
import importlib.metadata
from copy import deepcopy
import math
import runpy
from pathlib import Path

import numpy as np
import pandas as pd

from .cli import read_json, resolve, sha256
from .data.common import write_json

SCHEMA = "target-weights-v1"
EVALUATOR = "minute-close-targets-v1"
SIGNAL_COLUMNS = ["decision_at", "symbol", "weight"]


def number(value):
    return type(value) in (int, float) and math.isfinite(value)


def validate_config(cfg):
    if (cfg["schema"], cfg["evaluator"], cfg["price_unit"], cfg["volume_unit"]) != (
            SCHEMA, EVALUATOR, "RUB", "shares"):
        raise ValueError("Incompatible signal, evaluator or market units")
    lots = cfg["lot_sizes"]
    if not lots or any(not symbol or type(lot) is not int or lot <= 0 for symbol, lot in lots.items()):
        raise ValueError("Expected positive round lot for each symbol")
    cash, fee, participation = (cfg[k] for k in ("initial_cash", "fee_bps", "participation"))
    if not all(map(number, (cash, fee, participation))) or cash <= 0 or not 0 <= fee < 10000 or not 0 < participation <= 1:
        raise ValueError("Invalid capital, fee or participation")


def check_clock(series):
    if (not isinstance(series.dtype, pd.DatetimeTZDtype) or series.isna().any()
            or not series.eq(series.dt.floor("min")).all()):
        raise ValueError("Expected timezone-aware whole minutes")


def numerical(series):
    return series.dtype.kind in "iuf" and not series.isna().any() and np.isfinite(series).all()


def market(path, cfg):
    if (path.parent / "manifest.json").exists():
        from .data.cli import verify_dataset
        sample = verify_dataset(path.parent)
        if (path.name != "bars.parquet" or path.name not in sample["artifacts"]
                or sample["quality"].get("price_unit") != cfg["price_unit"]
                or sample["quality"].get("size_unit") != cfg["volume_unit"]):
            raise ValueError("Declared sample must supply bars in RUB and shares")
    bars = pd.read_parquet(path, columns=["board", "symbol", "bar_start", "bar_end", "close", "volume"])
    for field in ("bar_start", "bar_end"):
        check_clock(bars[field])
    if (bars.empty or bars.isna().any().any() or set(bars.symbol) != set(cfg["lot_sizes"])
            or not bars.board.eq(cfg["board"]).all() or bars.duplicated(["bar_end", "symbol"]).any()
            or not (bars.bar_end - bars.bar_start).eq(pd.Timedelta(minutes=1)).all()
            or not numerical(bars.close) or bars.close.le(0).any()
            or not numerical(bars.volume) or bars.volume.lt(0).any() or (bars.volume % 1 != 0).any()):
        raise ValueError("Invalid minute market data or instrument universe")
    return bars.sort_values(["bar_end", "symbol"]).reset_index(drop=True)


def decisions(signals, bars, symbols):
    if list(signals) != SIGNAL_COLUMNS:
        raise ValueError("Expected decision_at, symbol, weight")
    check_clock(signals.decision_at)
    if (signals.isna().any().any() or not numerical(signals.weight)
            or not signals.decision_at.is_monotonic_increasing
            or signals.duplicated(["decision_at", "symbol"]).any()):
        raise ValueError("Invalid, unordered or duplicate target weights")
    common = bars.groupby("bar_end").symbol.nunique()
    allowed = common.index[common == len(symbols)]
    result = {}
    for timestamp, group in signals.groupby("decision_at", sort=False):
        if (timestamp not in allowed or set(group.symbol) != set(symbols)
                or group.weight.abs().sum() > 1 + 1e-12):
            raise ValueError("Incomplete target snapshot, excessive gross weight or unavailable bars")
        result[timestamp] = dict(zip(group.symbol, group.weight, strict=True))
    return result


def simulate(bars, signals, cfg):
    symbols = list(cfg["lot_sizes"])
    schedule = decisions(signals, bars, symbols)
    holdings = dict.fromkeys(symbols, 0)
    target = holdings.copy()
    weights = dict.fromkeys(symbols, 0.)
    cash = cfg["initial_cash"]
    prices, trades, marks, inventory = {}, [], [], []
    decision_at = None
    for timestamp, group in bars.groupby("bar_end", sort=True):
        for bar in group.itertuples():
            symbol = bar.symbol
            prices[symbol] = bar.close
            lot = cfg["lot_sizes"][symbol]
            pending = target[symbol] - holdings[symbol]
            capacity = math.floor(bar.volume * cfg["participation"] / lot) * lot
            filled = max(-capacity, min(capacity, pending))
            if filled:
                fee = abs(filled) * bar.close * cfg["fee_bps"] / 10000
                cash -= filled * bar.close + fee
                holdings[symbol] += filled
                trades.append((timestamp, decision_at, symbol, filled, bar.close, fee))
        equity = cash + sum(holdings[s] * price for s, price in prices.items())
        if timestamp in schedule and schedule[timestamp] != weights:
            if equity <= 0:
                raise ValueError("Cannot size a target on nonpositive equity")
            decision_at = timestamp
            weights = schedule[timestamp]
            for s in symbols:
                lot = cfg["lot_sizes"][s]
                target[s] = math.trunc(weights[s] * equity / (prices[s] * lot)) * lot
        marks.append((timestamp, cash, equity))
        inventory.extend((timestamp, s, holdings[s], target[s]) for s in symbols)
    return (pd.DataFrame(trades, columns=["bar_end", "decision_at", "symbol", "shares", "price", "fee"]),
            pd.DataFrame(marks, columns=["bar_end", "cash", "equity"]),
            pd.DataFrame(inventory, columns=["bar_end", "symbol", "shares", "target_shares"]))


def run(args):
    root = resolve(args.output)
    root.mkdir(parents=True, exist_ok=False)
    meta = {"status": "running", "schema": SCHEMA, "evaluator": EVALUATOR,
            "stage": args.operation, "engine_sha256": sha256(Path(__file__)),
            "versions": {p: importlib.metadata.version(p) for p in ("numpy", "pandas", "pyarrow")}}
    write_json(root / "manifest.json", meta)
    try:
        path = resolve(args.bars)
        meta["bars_sha256"] = sha256(path)
        if args.operation == "generate":
            cfg = read_json(resolve(args.config))
        else:
            bundle = resolve(args.bundle)
            original = read_json(bundle / "manifest.json")
            if (original["status"], original["stage"], original["schema"], original["bars_sha256"]) != (
                    "complete", "generate", SCHEMA, meta["bars_sha256"]):
                raise ValueError("Incomplete or incompatible signal bundle or market data")
            if sha256(bundle / "signals.parquet") != original["signals_sha256"]:
                raise ValueError("Signal artifact modified")
            if original["engine_sha256"] != meta["engine_sha256"]:
                raise ValueError("Evaluator source differs from the version recorded at generation")
            meta["signal_manifest_sha256"] = sha256(bundle / "manifest.json")
            cfg = original["config"]
        validate_config(cfg)
        meta["config"] = cfg
        bars = market(path, cfg)
        meta["market_source"] = str(bars.attrs.get("market_source", "Локальный Parquet, источник не указан"))
        if args.operation == "generate":
            candidate = resolve(args.strategy)
            source = root / "candidate.py"
            source.write_bytes(candidate.read_bytes())
            meta["candidate_sha256"] = sha256(source)
            generate = runpy.run_path(str(source))["generate"]
            signals = generate(bars.copy(), list(cfg["lot_sizes"]), deepcopy(cfg["parameters"]))
            decisions(signals, bars, cfg["lot_sizes"])
            signals.to_parquet(root / "signals.parquet", index=False)
            meta["signals_sha256"] = sha256(root / "signals.parquet")
        else:
            signal_file = bundle / "signals.parquet"
            signals = pd.read_parquet(signal_file)
            if sha256(signal_file) != original["signals_sha256"]:
                raise ValueError("Signal artifact changed during read")
            trades, marks, positions = simulate(bars, signals, cfg)
            for name, table in (("fills", trades), ("account", marks), ("positions", positions)):
                table.to_parquet(root / (name + ".parquet"), index=False)
            metrics = {"initial_cash": cfg["initial_cash"], "final_equity": marks.equity.iloc[-1],
                       "net_pnl": marks.equity.iloc[-1] - cfg["initial_cash"], "fees": float(trades.fee.sum()),
                       "fills": len(trades), "max_drawdown_pct": float((1 - marks.equity / marks.equity.cummax()).max() * 100)}
            write_json(root / "performance.json", metrics)
            (root / "report.md").write_text(
                f"# Целевые позиции · {EVALUATOR}\n\n{marks.bar_end.iloc[0]} — {marks.bar_end.iloc[-1]}. "
                f"{meta['market_source']}. "
                f"Начальный капитал {cfg['initial_cash']:,.2f} ₽.\n\n"
                f"PnL после комиссий **{metrics['net_pnl']:,.2f} ₽**, комиссии {metrics['fees']:,.2f} ₽. "
                f"Исполнений {len(trades)}, максимальная просадка {metrics['max_drawdown_pct']:.3f}%.\n\n"
                "Конечные позиции оценены по последним наблюдаемым ценам. "
                "[Исполнения](fills.parquet) · [Счёт](account.parquet) · [Позиции](positions.parquet) · [Метрики](performance.json)\n",
                encoding="utf-8")
            meta["artifacts"] = {p.name: sha256(p) for p in root.iterdir() if p.name != "manifest.json"}
        if sha256(path) != meta["bars_sha256"]:
            raise ValueError("Market data changed during run")
        meta["status"] = "complete"
    except Exception as error:
        meta.update(status="failed", error=str(error))
        raise
    finally:
        write_json(root / "manifest.json", meta)
    print(root / "manifest.json")
    return 0
