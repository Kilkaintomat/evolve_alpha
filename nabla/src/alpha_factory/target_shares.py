"""Versioned share targets, independent minute-close POV and cash accounting."""
from copy import deepcopy
from dataclasses import dataclass
from decimal import Decimal
import importlib.metadata
from pathlib import Path
import runpy

import pandas as pd

from . import calendar_targets, target_weights
from .cli import read_json, resolve, sha256
from .data.common import write_json

SCHEMA = "target-shares-v1"
EVALUATOR = "minute-close-independent-pov-v1"
COLUMNS = ["decision_id", "decision_at", "valid_until", "symbol", "target_shares"]


@dataclass(frozen=True)
class Decision:
    id: str
    at: pd.Timestamp
    until: pd.Timestamp
    targets: dict


def execution_calendar(config):
    if (config["schema"], config["evaluator"]) != (SCHEMA, EVALUATOR):
        raise ValueError("Incompatible share-target contract or execution model")
    # Both profiles use the same dated sessions, fee, lot and participation units.
    return calendar_targets.calendar(dict(config, schema=calendar_targets.SCHEMA,
                                          evaluator=calendar_targets.EVALUATOR))


def schedule(signals, lots):
    if list(signals) != COLUMNS or signals.isna().any().any():
        raise ValueError("Expected complete columns: " + ", ".join(COLUMNS))
    for column in ("decision_at", "valid_until"):
        target_weights.check_clock(signals[column])
    if not (pd.api.types.is_signed_integer_dtype(signals.target_shares.dtype)
            and signals.target_shares.dtype.itemsize == 8):
        raise ValueError("target_shares must be signed int64")
    if any(not isinstance(value, str) or not value.strip() for value in signals.decision_id):
        raise ValueError("decision_id must be a nonempty string")

    by_id = {}
    by_time = {}
    width = len(lots)
    for start in range(0, len(signals), width):
        packet = signals.iloc[start:start + width]
        if (len(packet) != width or set(packet.symbol) != set(lots)
                or any(packet[c].nunique() != 1 for c in COLUMNS[:3])):
            raise ValueError("Each decision must be one contiguous complete instrument snapshot")
        row = packet.iloc[0]
        targets = dict(zip(packet.symbol, map(int, packet.target_shares), strict=True))
        if any(shares % lots[symbol] for symbol, shares in targets.items()):
            raise ValueError("Share target must be a multiple of the instrument lot size")
        if row.valid_until < row.decision_at:
            raise ValueError("Deadline precedes decision")
        decision = Decision(row.decision_id, row.decision_at, row.valid_until, targets)
        if decision.id in by_id:
            if by_id[decision.id] != decision:
                raise ValueError(f"Conflicting deliveries for decision {decision.id}")
            continue
        if by_time and decision.at <= next(reversed(by_time)):
            raise ValueError("New decisions require strictly increasing timestamps")
        by_id[decision.id] = decision
        by_time[decision.at] = decision
    return by_time


def simulate(bars, signals, config):
    sessions = execution_calendar(config)
    lots = config["lot_sizes"]
    events = schedule(signals, lots)
    bars_at = bars.groupby("bar_end").indices
    horizon = max(bars.bar_end.max(), max(events, default=bars.bar_end.max()))
    deadlines = {decision.until for decision in events.values() if decision.until <= horizon}
    clock = pd.DatetimeIndex(pd.to_datetime(sorted(set(bars_at) | set(events) | deadlines), utc=True))
    tradable = sessions.get_indexer(clock) >= 0
    participation = Decimal(str(config["participation"]))
    cash = config["initial_cash"]
    shares = dict.fromkeys(lots, 0)
    prices = {}
    active = None
    fills, account, inventory, outcomes = [], [], [], []

    def record(status, when):
        outcomes.append((active.id, active.at, active.until, when, status))

    for now, allowed in zip(clock.tz_convert(bars.bar_end.dt.tz), tradable, strict=True):
        if now in bars_at:
            for bar in bars.iloc[bars_at[now]].itertuples():
                symbol = bar.symbol
                prices[symbol] = bar.close
                if active is None or not allowed:
                    continue
                lot = lots[symbol]
                capacity = int(int(bar.volume) * participation // lot) * lot
                remaining = active.targets[symbol] - shares[symbol]
                quantity = max(-capacity, min(capacity, remaining))
                if quantity:
                    amount = quantity * bar.close
                    fee = abs(amount) * config["fee_bps"] / 10000
                    cash -= amount + fee
                    shares[symbol] += quantity
                    fills.append((active.id, active.at, now, symbol, quantity, bar.close, fee))
        if active is not None:
            if active.targets == shares:
                record("filled", now)
                active = None
            elif active.until == now or now in events:
                record("expired" if active.until == now else "replaced", now)
                active = None
        if now in events:
            active = events[now]
            if active.targets == shares or active.until == now:
                record("filled" if active.targets == shares else "expired", now)
                active = None
        equity = cash + sum(shares[symbol] * price for symbol, price in prices.items())
        account.append((now, cash, equity))
        targets = active.targets if active else shares
        inventory.extend((now, symbol, shares[symbol], targets[symbol]) for symbol in lots)
    if active is not None:
        record("pending_at_end", horizon)
    time_type = bars.bar_end.dtype
    return {
        "fills": pd.DataFrame(fills, columns=["decision_id", "decision_at", "bar_end", "symbol", "shares", "price", "fee"]).astype(
            {"decision_id": "string", "decision_at": time_type, "bar_end": time_type, "symbol": "string",
             "shares": "int64", "price": "float64", "fee": "float64"}),
        "account": pd.DataFrame(account, columns=["as_of", "cash", "equity"]),
        "positions": pd.DataFrame(inventory, columns=["as_of", "symbol", "shares", "target_shares"]),
        "decisions": pd.DataFrame(outcomes, columns=["decision_id", "decision_at", "valid_until", "as_of", "status"]).astype(
            {"decision_id": "string", "decision_at": time_type, "valid_until": time_type, "as_of": time_type, "status": "string"}),
    }


def save_report(output, tables, config, market_source):
    for name, frame in tables.items():
        frame.to_parquet(output / (name + ".parquet"), index=False)
    equity = tables["account"].equity
    fills = tables["fills"]
    metrics = {"initial_cash": config["initial_cash"], "final_equity": float(equity.iloc[-1]),
               "net_pnl": float(equity.iloc[-1] - config["initial_cash"]), "fees": float(fills.fee.sum()),
               "turnover_rub": float((fills.shares.abs() * fills.price).sum()), "fills": len(fills),
               "max_drawdown_pct": float((1 - equity / equity.cummax()).max() * 100)}
    write_json(output / "performance.json", metrics)
    (output / "report.md").write_text(
        f"# Минутное исполнение целей в акциях\n\n{market_source}. "
        f"{tables['account'].as_of.iloc[0]} — {tables['account'].as_of.iloc[-1]}.\n\n"
        f"Модель `{EVALUATOR}`, POV {config['participation']:.1%}, комиссия {config['fee_bps']} б.п. "
        f"Начальный капитал {metrics['initial_cash']:,.2f} ₽.\n\n"
        f"Чистый PnL {metrics['net_pnl']:,.2f} ₽, оборот {metrics['turnover_rub']:,.2f} ₽, "
        f"комиссии {metrics['fees']:,.2f} ₽. Исполнений {metrics['fills']}, "
        f"максимальная просадка {metrics['max_drawdown_pct']:.3f}%.\n\n"
        "[Решения](decisions.parquet) · [Исполнения](fills.parquet) · [Позиции](positions.parquet) · "
        "[Счёт](account.parquet) · [Метрики](performance.json)\n", encoding="utf-8")


def run(args):
    output = resolve(args.output)
    output.mkdir(parents=True, exist_ok=False)
    sources = (Path(__file__), Path(calendar_targets.__file__), Path(target_weights.__file__))
    meta = {"schema": SCHEMA, "evaluator": EVALUATOR, "stage": args.operation, "status": "running",
            "sources": {p.name: sha256(p) for p in sources},
            "versions": {n: importlib.metadata.version(n) for n in ("numpy", "pandas", "pyarrow")}}
    write_json(output / "manifest.json", meta)
    try:
        path = resolve(args.bars)
        meta["bars_sha256"] = sha256(path)
        if args.operation == "generate":
            config = read_json(resolve(args.config))
        else:
            bundle = resolve(args.bundle)
            manifest_path = bundle / "manifest.json"
            meta["generation_manifest"] = sha256(manifest_path)
            original = read_json(manifest_path)
            if (original["status"], original["stage"]) != ("complete", "generate"):
                raise ValueError("Expected a complete generation bundle")
            for key in ("schema", "evaluator", "bars_sha256", "sources", "versions"):
                if original[key] != meta[key]:
                    raise ValueError(f"Incompatible signal bundle: {key}")
            config = original["config"]
        execution_calendar(config)
        meta["config"] = config
        bars = target_weights.market(path, config)
        meta["market_source"] = str(bars.attrs.get("market_source", "Локальный Parquet"))
        if args.operation == "generate":
            candidate = output / "candidate.py"
            candidate.write_bytes(resolve(args.strategy).read_bytes())
            generate = runpy.run_path(str(candidate))["generate"]
            signals = generate(bars.copy(), list(config["lot_sizes"]), deepcopy(config["parameters"]))
            schedule(signals, config["lot_sizes"])
            signals.to_parquet(output / "signals.parquet", index=False)
        else:
            signal_file = bundle / "signals.parquet"
            expected = original["artifacts"]["signals.parquet"]
            if sha256(signal_file) != expected:
                raise ValueError("Signal artifact modified")
            signals = pd.read_parquet(signal_file)
            if sha256(signal_file) != expected or sha256(manifest_path) != meta["generation_manifest"]:
                raise ValueError("Signal bundle changed during read")
            save_report(output, simulate(bars, signals, config), config, meta["market_source"])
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
