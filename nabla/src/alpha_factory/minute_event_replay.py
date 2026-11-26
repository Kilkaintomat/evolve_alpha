"""Independent minute POV on saved share targets with a versioned corporate event book."""
from decimal import Decimal
import hashlib
import importlib.metadata
import json
from pathlib import Path

import pandas as pd

from . import calendar_targets, corporate_actions as ca, event_report, target_shares, target_weights
from .cli import ROOT, read_json, resolve, sha256
from .data.common import write_json


def simulate(bars, signals, config, snapshot):
    if (config["schema"], config["evaluator"]) != (target_shares.SCHEMA, ca.MODEL):
        raise ValueError(f"Expected {target_shares.SCHEMA} and {ca.MODEL}")
    sessions = target_shares.execution_calendar(dict(config, evaluator=target_shares.EVALUATOR))
    actions, payments = ca.postings(snapshot, config["lot_sizes"], sessions)
    decisions = target_shares.schedule(signals, config["lot_sizes"])
    bars_at = bars.groupby("bar_end").indices
    start = sessions[0].left.tz_convert(ca.MOSCOW).normalize()
    end = sessions[-1].right
    if bars.bar_end.min() < start or bars.bar_end.max() > end or any(t < start or t > end for t in decisions):
        raise ValueError("Bar or decision outside configured replay horizon")
    deadlines = {d.until for d in decisions.values() if d.until <= end}
    clock = pd.DatetimeIndex(sorted({start, end} | set(bars_at) | set(decisions) | deadlines
                                     | set(actions) | set(payments)), dtype="datetime64[ns, UTC]")
    lots = config["lot_sizes"]
    participation = Decimal(str(config["participation"]))
    shares = dict.fromkeys(lots, 0)
    cash = config["initial_cash"]
    prices = {}
    book = ca.EventBook()
    active, targets = None, None
    account, positions, fills, outcomes = [], [], [], []

    for now, index in zip(clock.tz_convert(ca.MOSCOW), sessions.get_indexer(clock), strict=True):
        rows = bars.iloc[bars_at[now]] if now in bars_at else None
        # A bar ending at local midnight contains the previous day's market in
        # old units. Mark it before processing that boundary; it cannot fill.
        if rows is not None and now == now.normalize():
            for bar in rows.itertuples():
                prices[bar.symbol] = bar.close
                book.stale.discard(bar.symbol)
            rows = None
        if now in actions or now in payments:
            cash += book.post(now, actions.get(now, ()), payments.get(now, ()), shares, targets, prices, lots)
        if rows is not None:
            for bar in rows.itertuples():
                symbol = bar.symbol
                prices[symbol] = bar.close
                book.stale.discard(symbol)
                if active is None or index < 0:
                    continue
                lot = lots[symbol]
                capacity = int(int(bar.volume) * participation // lot) * lot
                remaining = targets[symbol] - shares[symbol]
                quantity = max(-capacity, min(capacity, remaining))
                if quantity:
                    amount = quantity * bar.close
                    fee = abs(amount) * config["fee_bps"] / 10000
                    cash -= amount + fee
                    shares[symbol] += quantity
                    fills.append((active.id, active.at, now, symbol, quantity, bar.close, fee))
        if active is not None:
            if targets == shares or active.until == now or now in decisions:
                status = "filled" if targets == shares else "expired" if active.until == now else "replaced"
                outcomes.append((active.id, now, status))
                active, targets = None, None
        if now in decisions:
            active = decisions[now]
            targets = active.targets.copy()
            if targets == shares or active.until == now:
                outcomes.append((active.id, now, "filled" if targets == shares else "expired"))
                active, targets = None, None
        pending = float(sum(book.pending.values()))
        stale = any(shares[s] for s in book.stale)
        equity = None if stale else cash + pending + sum(shares[s] * p for s, p in prices.items())
        account.append((now, cash, pending, equity, None if stale else equity - config["initial_cash"], stale))
        for symbol, held in shares.items():
            target = targets[symbol] if active else held
            positions.append((now, symbol, held, target, target - held))
    if active is not None:
        outcomes.append((active.id, end.tz_convert(ca.MOSCOW), "pending_at_end"))
    journal_columns = ["as_of", "event_id", "symbol", "posting", "basis_shares",
                       "shares_after", "pending_delta", "cash_delta"]
    # Construct nullable quantities directly so a payment with a missing basis
    # cannot coerce the entire int64 column to float and round large share counts.
    journal = pd.DataFrame(book.journal, columns=journal_columns, dtype=object).astype({
        "as_of": f"datetime64[ns, {ca.MOSCOW}]", "event_id": "string", "symbol": "string",
        "posting": "string", "basis_shares": "Int64", "shares_after": "int64",
        "pending_delta": "float64", "cash_delta": "float64"})
    clock_dtype = f"datetime64[ns, {ca.MOSCOW}]"
    fill_table = pd.DataFrame(fills, columns=["decision_id", "decision_at", "bar_end", "symbol",
                                               "shares", "price", "fee"]).astype({
        "decision_id": "string", "decision_at": clock_dtype, "bar_end": clock_dtype,
        "symbol": "string", "shares": "int64", "price": "float64", "fee": "float64"})
    return {
        "account": pd.DataFrame(account, columns=["as_of", "cash", "pending", "equity", "net_pnl", "stale"]),
        "positions": pd.DataFrame(positions, columns=["as_of", "symbol", "shares", "target_shares", "remaining_shares"]),
        "fills": fill_table,
        "decisions": pd.DataFrame(outcomes, columns=["decision_id", "as_of", "status"]).astype(
            {"decision_id": "string", "as_of": clock_dtype, "status": "string"}),
        "events": journal,
    }


def run(args):
    out = resolve(args.output)
    out.mkdir(parents=True, exist_ok=False)
    meta = {"status": "running", "evaluator": ca.MODEL, "signal_schema": target_shares.SCHEMA,
            "event_schema": ca.SCHEMA}
    write_json(out / "manifest.json", meta)
    try:
        files = {k: resolve(getattr(args, k)) for k in ("bars", "targets", "events", "config")}
        meta["inputs"] = {k: sha256(path) for k, path in files.items()}
        meta["sources"] = {p.name: sha256(p) for p in map(Path, (
            __file__, ca.__file__, event_report.__file__, target_shares.__file__, calendar_targets.__file__, target_weights.__file__))}
        meta["versions"] = {n: importlib.metadata.version(n) for n in ("numpy", "pandas", "pyarrow")}
        config = read_json(files["config"])
        dataset = config.get("event_dataset")
        if dataset is not None:
            if (not isinstance(dataset, dict) or set(dataset) != {"source", "coverage_start", "coverage_end"}
                    or not isinstance(dataset["source"], str) or not dataset["source"].strip()
                    or ca.parse_date(dataset["coverage_start"]) > ca.parse_date(dataset["coverage_end"])):
                raise ValueError("Invalid declared event_dataset source or coverage dates")
        calendar_bytes = json.dumps(config["sessions"], sort_keys=True, separators=(",", ":")).encode()
        meta.update(config=config, event_file=files["events"].name, declared_event_dataset=dataset,
                    calendar_sha256=hashlib.sha256(calendar_bytes).hexdigest(),
                    long_factor=str(ca.FACTOR), short_factor=str(ca.FACTOR))
        bars = target_weights.market(files["bars"], config)
        snapshot = read_json(files["events"])
        meta["market_source"] = str(bars.attrs.get("market_source", "Локальный Parquet без описания источника"))
        tables = simulate(bars, pd.read_parquet(files["targets"]), config, snapshot)
        if meta["inputs"] != {k: sha256(path) for k, path in files.items()}:
            raise ValueError("Input changed during event replay")
        account, fills = tables["account"], tables["fills"]
        last = account.iloc[-1]
        equity = account.equity.dropna()
        metrics = dict(initial_cash=config["initial_cash"], final_cash=float(last.cash),
                       final_pending=float(last.pending), final_equity=None if last.stale else float(last.equity),
                       net_pnl=None if last.stale else float(last.net_pnl),
                       fees=float(fills.fee.sum()), turnover_rub=float((fills.shares.abs() * fills.price).sum()),
                       fills=len(fills), max_drawdown_pct=float((1 - equity / equity.cummax()).max() * 100))
        for name, frame in tables.items():
            frame.to_parquet(out / (name + ".parquet"), index=False)
        write_json(out / "performance.json", metrics)
        event_report.write_report(out, metrics, tables, snapshot, meta, files, ROOT)
        meta.update(status="complete", artifacts={p.name: sha256(p) for p in sorted(out.iterdir())
                                                  if p.name != "manifest.json"})
    except Exception as error:
        meta.update(status="failed", error=str(error))
        raise
    finally:
        write_json(out / "manifest.json", meta)
    print(out / "performance.json")
    return 0
