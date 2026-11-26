"""Replay pair share targets and optionally qualify the monetary path against a pinned run."""
from pathlib import Path
import sys

import numpy as np
import pandas as pd

from . import minute_signals, pair_execution as pair, target_shares
from .cli import resolve, sha256, write_json


def compare_reference(traces, daily, golden, path):
    with np.load(path, allow_pickle=False) as expected:
        if set(traces) != set(expected.files):
            raise ValueError("Reference trace dates differ")
        for day, actual in traces.items():
            reference = expected[day][:, pair.REF_COLUMNS]
            if actual.shape != reference.shape:
                raise ValueError(f"Trace length differs on {day}")
            same = (actual == reference) | (np.isnan(actual) & np.isnan(reference))
            if not same.all():
                i, j = np.argwhere(~same)[0]
                raise ValueError(f"{day} minute {int(actual[i,0])} {pair.TRACE[j]}: "
                                 f"expected {reference[i,j]}, got {actual[i,j]}")
    for row, expected in zip(daily, golden["daily"], strict=True):
        for field, value in row.items():
            if value != expected[field]:
                raise ValueError(f"{row['day']} {field}: expected {expected[field]}, got {value}")


def independent_probe(days, frames, signals, config, traces, rates):
    """Run the released close evaluator; then isolate the rate change on the first order."""
    market, sessions = [], []
    stamps = {}
    for day in days:
        frame = frames[day.day]
        clock = frame.index.tz_localize("Europe/Moscow")
        stamps[day.day] = clock
        sessions.append(dict(open=str(clock[0] - pd.Timedelta(minutes=1)), close=str(clock[-1])))
        for symbol, prefix in zip(pair.SYMBOLS, ("left", "right"), strict=True):
            market.append(pd.DataFrame(dict(bar_end=clock, symbol=symbol, close=frame[prefix+"_close"],
                                            volume=frame[prefix+"_volume"])).dropna())
    bars = pd.concat(market, ignore_index=True).sort_values(["bar_end", "symbol"])
    common = dict(schema=target_shares.SCHEMA, evaluator=target_shares.EVALUATOR,
                  price_unit="RUB", volume_unit="shares", lot_sizes={"CHMF": 1, "NLMK": 10},
                  initial_cash=1_000_000, participation=config.participation, fee_bps=config.cost_bps,
                  sessions=sessions)
    tables = target_shares.simulate(bars, signals, common)
    positions = tables["positions"].pivot(index="as_of", columns="symbol", values="shares")
    # Neither symbols' bars nor a decision may be present on a grid minute.
    positions_by_day = []
    for day in days:
        trace = traces[day.day]
        positions_by_day.append(pd.DataFrame(trace[:, 7:9] * day.daily[4:6],
                                index=stamps[day.day][:len(trace)], columns=pair.SYMBOLS))
    reference = pd.concat(positions_by_day)
    observed = positions.reindex(reference.index, method="ffill").fillna(0)
    different = (observed != reference).any(axis=1)
    result = {"decisions": signals.decision_id.nunique(), "fills": len(tables["fills"]),
              "model": target_shares.EVALUATOR, "first_position_difference": None}
    if different.any():
        at = different[different].index[0]
        result["first_position_difference"] = dict(time=at.isoformat(),
            independent=observed.loc[at].astype(int).to_dict(), historical=reference.loc[at].astype(int).to_dict())
    if not rates:
        return result
    first_id, *pair_rates = rates[0]
    first = signals[signals.decision_id == first_id]
    start = first.decision_at.iloc[0]
    if not different.any() or not start < at <= first.valid_until.iloc[0]:
        return result
    if signals.loc[signals.decision_at.between(start, at), "decision_id"].nunique() != 1:
        return result
    # With fixed share targets and independent cash-unconstrained fills, each leg
    # can be run alone at its own rate; no change to the released evaluator.
    by_leg = {}
    for symbol, rate in zip(pair.SYMBOLS, pair_rates, strict=True):
        leg_bars = bars[bars.symbol.eq(symbol) & bars.bar_end.between(start, at)]
        if leg_bars.empty:
            continue
        leg_config = dict(common, participation=rate, lot_sizes={symbol: common["lot_sizes"][symbol]})
        leg = target_shares.simulate(leg_bars, first[first.symbol == symbol], leg_config)
        by_leg[symbol] = {"participation": rate, "shares": int(leg["positions"].iloc[-1].shares)}
    result["first_order_with_pair_rates"] = dict(at=at.isoformat(), legs=by_leg)
    return result


def run(args):
    from . import calendar_targets, target_weights
    sys.path.insert(0, str(pair.REFERENCE))
    from alpha_pairs_candles.inputs import load_pair, reference_config

    run_dir, target_file, output = (resolve(p) for p in (args.run, args.targets, args.output))
    output.mkdir(parents=True, exist_ok=False)
    info = dict(status="running", schema=target_shares.SCHEMA, evaluator=pair.MODEL,
                sources={p.name: sha256(p) for p in map(Path, (
                    __file__, pair.__file__, minute_signals.__file__, target_shares.__file__,
                    calendar_targets.__file__, target_weights.__file__))})
    write_json(output / "manifest.json", info)
    try:
        info.update(reference_sha256=sha256(run_dir / "manifest.json"), targets_sha256=sha256(target_file))
        settings, golden, manifest = minute_signals.reference(run_dir)
        config, spread = reference_config(), settings["spread_bps"]
        info.update(spread_bps=spread, participation=config.participation, cost_bps=config.cost_bps,
                    dividend_factor=0.87, dependencies=manifest["dependencies"])
        loaded = load_pair(resolve(settings["data_root"]), resolve(settings["context"]),
                           count=settings["days"], spread_bps=spread, include_frames=args.compare)
        days = [d for window in minute_signals.windows(loaded[0]) for d in window]
        if not days:
            raise ValueError("No out-of-sample days")
        signals = pd.read_parquet(target_file)
        traces, daily, fills, rates = pair.simulate(days, loaded[1], signals, config, spread)
        np.savez_compressed(output / "execution.npz", **traces)
        write_json(output / "daily.json", daily)
        fills.to_parquet(output / "fills.parquet", index=False)
        info.update(days=len(days), minutes=sum(map(len, traces.values())), fills=len(fills),
                    decisions=signals.decision_id.nunique(), final_marked_pl=daily[-1]["marked_pl"],
                    trace_columns=pair.TRACE, qualification="uncompared")
        if args.compare:
            path = run_dir / "minute-traces.npz"
            if sha256(path) != manifest["artifacts"][path.name]:
                raise ValueError("Reference minute trace changed")
            compare_reference(traces, daily, golden, path)
            probe = independent_probe(days, loaded[2], signals, config, traces, rates)
            write_json(output / "independent-comparison.json", probe)
            info["qualification"] = "exact_execution_fields_and_daily_account"
        if any(sha256(path) != digest for path, digest in manifest["inputs"].items()):
            raise ValueError("Market files changed during replay")
        if sha256(target_file) != info["targets_sha256"] or sha256(run_dir / "manifest.json") != info["reference_sha256"]:
            raise ValueError("Inputs changed during replay")
        info.update(status="complete", artifacts={p.name: sha256(p) for p in sorted(output.iterdir())
                                                  if p.name != "manifest.json"})
    except Exception as error:
        info.update(status="failed", error=str(error))
        raise
    finally:
        write_json(output / "manifest.json", info)
    print(output / "manifest.json")
    return 0
