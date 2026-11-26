"""Read Alpha Factory worker and account-statement artifacts without running a strategy."""

import csv
import io
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from .alpha import parquet
from .common import CUTOFF, base, window
from .extended import numbers


def csv_rows(arc, name):
    return list(csv.DictReader(io.StringIO(arc.data(name).decode("utf-8-sig"))))


def collect(arc, entity):
    manifest = arc.json("manifest.json", {})
    perf = arc.json("performance.json", {}, record=True)
    summary = arc.json("summary.json", {})
    ident = (
        manifest.get("strategy_id")
        or summary.get("strategy_id")
        or manifest.get("evaluator")
        or arc.root.name
    )
    if entity and entity != ident:
        raise ValueError(f"Available entity: {ident}")
    doc = base("alpha-factory", arc.root.name, arc)
    doc.update(
        entity={"id": ident, "name": ident, "kind": "strategy"},
        method=perf.get("evaluator")
        or manifest.get("evaluator")
        or manifest.get("backend"),
        calculation={"annualization": 252},
        basis="nav",
        benchmark=None,
    )
    doc["protocol"] = {
        "description": perf.get("sample_warning") or manifest.get("status") or ""
    }
    native = dict(numbers(perf))
    native.update(
        numbers({k: v for k, v in summary.items() if k != "settings"}, "summary.")
    )
    cash = perf.get("initial_cash", perf.get("initial_capital"))
    observations = []
    role = "archive"
    if (arc.root / "portfolio.csv").is_file():
        rows = csv_rows(arc, "portfolio.csv")
        prior = cash
        for r in rows:
            day = r["date"][:10]
            if day > CUTOFF:
                raise ValueError("Portfolio exceeds cutoff")
            value = float(r["portfolio_value"])
            if observations and value <= 0:
                raise ValueError(
                    "Nonpositive Paris portfolio value after the first live mark"
                )
            if prior is not None and value > 0:
                observations.append(dict(date=day, net_pnl_rub=value - prior))
                prior = value
        if rows:
            arc.evidence["portfolio.csv"] = rows
            for key in (
                "ruonia_income_today",
                "dividend_income_today",
                "pair_income_today",
                "daily_commission",
            ):
                if key in rows[0]:
                    native[key + ".sum_rub"] = sum(
                        float(r[key]) for r in rows if r[key]
                    )
            # Captured reporter's config writes cache directories on import. Isolate it.
            with tempfile.TemporaryDirectory() as temp:
                result = subprocess.run(
                    [
                        sys.executable,
                        str(Path(__file__).with_name("paris_tables.py")),
                        str(arc.root / "portfolio.csv"),
                    ],
                    cwd=temp,
                    env={
                        **os.environ,
                        "ALPHA_FACTORY_RUN_ROOT": temp,
                        "ALPHA_FACTORY_DATA_ROOT": temp,
                    },
                    capture_output=True,
                    text=True,
                    check=True,
                )
                native.update(json.loads(result.stdout))
    elif (arc.root / "account.parquet").is_file():
        import pandas as pd

        frame = parquet(arc, "account.parquet")
        stamps = pd.to_datetime(
            frame["as_of"] if "as_of" in frame else frame["bar_end"]
        )
        if not stamps.is_monotonic_increasing or (
            len(stamps) and stamps.max().date().isoformat() > CUTOFF
        ):
            raise ValueError("Account dates unordered or beyond cutoff")
        if "stale" in frame:
            frame = frame.loc[~frame.stale]
        by_day = frame.groupby(stamps.loc[frame.index].dt.date).last()
        prior = cash
        for day, r in by_day.iterrows():
            if prior is not None:
                observations.append(
                    dict(date=day.isoformat(), net_pnl_rub=float(r.equity) - prior)
                )
            prior = float(r.equity)
        if (arc.root / "positions.parquet").is_file():
            positions = parquet(arc, "positions.parquet")
            clock = "as_of" if "as_of" in positions else "bar_end"
            if {clock, "symbol", "shares"} <= set(positions):
                positions[clock] = pd.to_datetime(positions[clock])
                grouped = positions.groupby([clock, "symbol"]).shares.sum()
                names = grouped.ne(0).groupby(level=0).sum()
                last = (
                    stamps.loc[frame.index]
                    .groupby(stamps.loc[frame.index].dt.date)
                    .last()
                )
                for obs in observations:
                    day = pd.Timestamp(obs["date"]).date()
                    ts = last.loc[day]
                    if ts not in names:
                        continue
                    obs["names"] = int(names[ts])
                    mark = by_day.loc[day]
                    if obs["names"] <= 1 and mark["equity"] > 0:
                        obs["max_abs_weight"] = (
                            abs(mark["equity"] - mark["cash"] - mark.get("pending", 0))
                            / mark["equity"]
                        )
        if (arc.root / "fills.parquet").is_file():
            fills = parquet(arc, "fills.parquet")
            if {"bar_end", "shares", "price", "fee"} <= set(fills):
                dates = pd.to_datetime(fills.bar_end).dt.date
                volume = (fills.shares * fills.price).abs().groupby(dates).sum()
                costs = fills.fee.groupby(dates).sum()
                for r in observations:
                    day = pd.Timestamp(r["date"]).date()
                    r.update(
                        turnover_rub=float(volume.get(day, 0)),
                        cost_rub=float(costs.get(day, 0)),
                    )
    elif (arc.root / "walk-forward.json").is_file():
        walk = arc.json("walk-forward.json")
        native.update(
            numbers(
                {
                    k: v
                    for k, v in walk.items()
                    if k
                    in (
                        "final_marked_pl",
                        "sampled_drawdown",
                        "peak",
                        "total_commissions",
                    )
                }
            )
        )
        role = "oos"
        doc["basis"] = "marked_pnl"
        for r in walk.get("daily", []):
            if str(r["day"]).replace("-", "")[:8] > CUTOFF.replace("-", ""):
                raise ValueError("Walk-forward exceeds cutoff")
        days = walk.get("daily") or []
        if days:
            from .pairs import day

            native["oos_sessions"] = len(days)
            native["dividend_cash"] = (
                sum(r["dividend_cash"] for r in days)
                if all("dividend_cash" in r for r in days)
                else None
            )
            doc["protocol"]["description"] += (
                ". OOS " + day(days[0]["day"]) + " — " + day(days[-1]["day"])
            )
        folds = []
        trials = []
        for idx, fold in enumerate(walk.get("windows", [])):
            for j, t in enumerate(fold.get("trials", [])):
                trials.append(
                    {
                        "id": f"fold-{idx + 1}/IS-{j}",
                        "native_metrics": {
                            k: v
                            for k, v in t.items()
                            if k not in ("IS_marks", "parameters", "final_state")
                        },
                    }
                )
            fields = {
                k: v
                for k, v in fold.items()
                if k
                not in (
                    "IS_marks",
                    "account_before",
                    "account_after",
                    "trials",
                    "selected_parameters",
                )
            }
            folds.append(
                {
                    "fold": idx + 1,
                    **{
                        k: v
                        for k, v in fields.items()
                        if isinstance(v, (float, int, str))
                    },
                }
            )
        doc["selection"]["candidates"] = trials
        doc["supplementary_tables"] = {"Walk-forward · окна штатного оценщика": folds}
    if perf.get("last_date") and str(perf["last_date"])[:10] > CUTOFF:
        raise ValueError("Factory archive exceeds cutoff")
    if observations:
        dates = [r["date"] for r in observations]
        if dates != sorted(set(dates)) or dates[-1] > CUTOFF:
            raise ValueError("Expected ordered unique daily valuations through cutoff")
    period = (
        observations[0]["date"] + " — " + observations[-1]["date"]
        if observations
        else str(perf.get("first_date", "—")) + " — " + str(perf.get("last_date", "—"))
    )
    main = {
        k: v
        for k, v in native.items()
        if k
        in (
            "net_pnl",
            "final_equity",
            "cagr",
            "sharpe_excess_ruonia",
            "max_drawdown",
            "max_drawdown_pct",
            "final_marked_pl",
            "sampled_drawdown",
        )
    }
    w = window(
        role, main, period, len(observations) or perf.get("rows"), native_metrics=native
    )
    if native:
        w["status"] = "available"
    if role == "archive":
        w["label"] = "Весь опубликованный период"
    if observations and cash:
        w.update(daily=observations, capital_rub=cash)
    doc["windows"] = [w]
    doc["columns"] = list(main)
    return doc
