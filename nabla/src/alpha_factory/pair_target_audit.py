"""Qualification only: observe the pinned Python kernel and replay with external sizing."""
from contextlib import contextmanager
import inspect
import sys
from pathlib import Path
import runpy
from types import FunctionType, SimpleNamespace

import pandas as pd

from . import minute_signals
from .cli import ROOT, read_json, resolve, sha256
from .data.common import write_json

POLICY = ROOT / "strategies/pairs-minute/baseline/position_policy.py"
REFERENCE = ROOT / "backtests/pairs-minute/reference"


def replace_section(source, start, end, replacement):
    if source.count(start) != 1 or source.count(end) != 1:
        raise ValueError("Pinned kernel instrumentation points differ")
    left = source.index(start)
    right = source.index(end, left)
    return source[:left] + replacement + source[right:]


def diagnostic_runner(spread, external, record):
    from alpha_pairs_candles import execution
    from alpha_pairs_minute.frozen.src.pairs_minute import signal_kernel

    runner = execution._runner(False, spread)
    source = inspect.getsource(signal_kernel._kernel_modes)
    # The kernel is a trusted, hash-pinned repository file. Only the private
    # diagnostic copy gets the feedback hooks; the production dispatcher is intact.
    begin = "                close = ("
    end = "                if terminated:"
    sizing = "                    if close:\n                        sizes ="
    publish = "                    _new_order("
    if external:
        source = replace_section(source, begin, end, """                action = decide(mode, int(state[3]), int(state[4]), loss_triggered)
                close = action == "close"
                entry = action == "enter"
""")
        source = replace_section(source, sizing, publish, """                    held = (int(state[1]), int(state[2]))
                    lots = (int(daily[4]), int(daily[5]))
                    targets = target_shares(action, mode, c[2], held, lots, row[9:11])
                    deltas = tuple(target // lot - old for target, lot, old in zip(targets, lots, held))
                    sizes = tuple(abs(delta) for delta in deltas)
                    sides = tuple(_sign(delta) for delta in deltas)
                    state[3] = 0 if close else mode
""")
    marker = "                elif close or entry:\n"
    if source.count(marker) != 1 or source.count(publish) != 1:
        raise ValueError("Missing unique order observation point")
    source = source.replace(marker, marker + """                    prior = (int(state[1]), int(state[2]), float(state[0]))
                    replacing = bool(order[0])
                    previous_mode, reentry = int(state[3]), int(state[4])
""")
    source = source.replace(publish, """                    record(now, final_end, mode, previous_mode, reentry, close, loss_triggered,
                           replacing, prior, state, daily, sides, sizes, row)
""" + publish)
    namespace = dict(runner.__globals__, record=record)
    if external:
        policy = runpy.run_path(str(POLICY))
        namespace.update(decide=policy["decide"], target_shares=policy["target_shares"])
    exec(compile(source, "<pinned pair audit>", "exec"), namespace)
    return FunctionType(runner.__code__, namespace, argdefs=runner.__defaults__)


@contextmanager
def observe(external, rows, spread, *, expected=None):
    from alpha_pairs_candles import execution, walk_forward
    day = None

    def record(minute, session_end, mode, previous, reentry, close, loss, replacing,
               prior, state, daily, sides, sizes, row):
        when = pd.Timestamp(day, tz="Europe/Moscow") + pd.Timedelta(minutes=int(minute))
        until = when.normalize() + pd.Timedelta(minutes=int(session_end))
        for leg, symbol in enumerate(("CHMF", "NLMK")):
            lot = int(daily[4 + leg])
            held = int(state[1 + leg]) * lot
            delta = int(sides[leg]) * int(sizes[leg]) * lot
            order = {"decision_id": "pair-" + when.isoformat(), "decision_at": when,
                         "valid_until": until, "symbol": symbol, "target_shares": held + delta,
                         "action": "close" if close else "enter", "mode": mode, "previous_mode": previous,
                         "reentry": reentry, "loss_triggered": loss, "replacing": replacing,
                         "before_settle_shares": prior[leg] * lot, "after_settle_shares": held,
                         "before_settle_cash": prior[2], "after_settle_cash": float(state[0]),
                         "round_lot": lot, "sizing_price": float(row[9 + leg]), "order_shares": delta}
            if expected is not None:
                index = len(rows)
                if index >= len(expected):
                    raise ValueError(f"Extra decision on {when} for {symbol}")
                for field, value in order.items():
                    if value != expected[index][field]:
                        raise ValueError(f"Decision mismatch at {when} for {symbol}: {field}, "
                                         f"expected {expected[index][field]}, got {value}")
            rows.append(order)

    runner = diagnostic_runner(spread, external, record)
    run_day = FunctionType(execution.run_day.__code__, dict(vars(execution), _runner=lambda *_: runner))
    run_day.__kwdefaults__ = execution.run_day.__kwdefaults__
    original = walk_forward.run_day

    def wrapped(prepared, *args, **kwargs):
        nonlocal day
        day = prepared.day
        return run_day(prepared, *args, **dict(kwargs, compiled=False))

    walk_forward.run_day = wrapped
    try:
        yield
    finally:
        walk_forward.run_day = original


def run(args):
    ref, output = resolve(args.run), resolve(args.output)
    settings, _, _ = minute_signals.reference(ref)
    sys.path.insert(0, str(REFERENCE))
    output.mkdir(parents=True, exist_ok=False)
    meta = {"status": "running", "policy_sha256": sha256(POLICY), "audit_sha256": sha256(Path(__file__)),
            "reference_sha256": sha256(ref / "manifest.json")}
    write_json(output / "manifest.json", meta)
    try:
        expected = None
        for phase in ("reference", "external-policy"):
            rows = []
            with observe(phase == "external-policy", rows, settings["spread_bps"], expected=expected):
                minute_signals.run(SimpleNamespace(run=ref, output=output / phase))
            replay = read_json(output / phase / "manifest.json")
            if replay["reference_sha256"] != meta["reference_sha256"]:
                raise ValueError("Reference run changed between audit passes")
            if expected is not None and len(rows) != len(expected):
                raise ValueError("External policy emitted fewer decisions")
            pd.DataFrame(rows).to_parquet(output / phase / "orders.parquet", index=False)
            if phase == "reference":
                expected = rows
        if not expected:
            raise ValueError("No order decisions to qualify on this interval")
        orders = pd.DataFrame(expected)
        from .target_shares import COLUMNS, schedule
        targets = orders[COLUMNS]
        schedule(targets, {"CHMF": 1, "NLMK": 10})
        targets.to_parquet(output / "targets.parquet", index=False)
        decisions = orders.drop_duplicates("decision_id")
        changed = orders.before_settle_shares != orders.after_settle_shares
        meta.update(status="complete", decisions=len(decisions), replacements=int(decisions.replacing.sum()),
                    settlement_changed_positions=orders.loc[changed, "decision_id"].nunique(),
                    reentries=int((decisions.reentry.eq(1) & decisions.action.eq("enter")).sum()),
                    loss_closes=int(decisions.loss_triggered.sum()), targets_sha256=sha256(output / "targets.parquet"),
                    artifacts={str(p.relative_to(output)): sha256(p) for p in sorted(output.glob("*/*.parquet"))})
    except Exception as exc:
        meta.update(status="failed", error=str(exc))
        raise
    finally:
        write_json(output / "manifest.json", meta)
    print(output / "manifest.json")
    return 0
