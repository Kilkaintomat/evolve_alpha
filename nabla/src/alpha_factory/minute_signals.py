"""Materialize and replay the pinned CHMF/NLMK n60 OOS modes."""
from contextlib import contextmanager
from dataclasses import asdict
import importlib.metadata
import json
import sys

import numpy as np
import pandas as pd

from .cli import ROOT, read_json, resolve, sha256, verify_sources, write_json
from .worker import input_files

SCHEMA = "n60-pair-modes-v1"
COLUMNS = ["window", "day", "minute_msk", "mode"]
CANDIDATE = "strategies/pairs-minute/baseline/candidate.py"


def reference(run):
    manifest = read_json(run / "manifest.json")
    spec = manifest["request"]
    if (manifest["status"] != "complete" or spec["strategy_id"] != "pairs-minute-baseline"
            or spec["candidate"] != CANDIDATE or spec["backend"] != "pairs-minute"):
        raise ValueError("Expected a complete CHMF/NLMK reference run (pairs-minute-baseline)")
    pins = verify_sources()
    if manifest["source_manifest"] != pins:
        raise ValueError("Reference sources differ from the recorded versions")
    for package, version in manifest["dependencies"].items():
        if importlib.metadata.version(package) != version:
            raise ValueError(f"Dependency version differs: {package}")
    if {str(p): sha256(p) for p in input_files(spec)} != manifest["inputs"]:
        raise ValueError("Reference market inputs differ")
    path = run / "walk-forward.json"
    if sha256(path) != manifest["artifacts"][path.name]:
        raise ValueError("Reference walk-forward result changed")
    return spec["config"], read_json(path), manifest


def packet(index, day, modes):
    return pd.DataFrame({"window": index, "day": day.day,
                         "minute_msk": day.rows[:, 0].astype(int), "mode": modes})


def windows(days):
    for start in range(240, len(days), 20):
        yield days[start:start + 20]


@contextmanager
def observe_oos(days):
    """Observe the pinned runner in its dedicated process. IS uses diagnostic=False."""
    from alpha_pairs_candles import walk_forward

    original = walk_forward.run_day
    groups = {day.day: i for i, group in enumerate(windows(days)) for day in group}
    packets, traces = [], {}

    def observed(day, modes, *args, **kwargs):
        result = original(day, modes, *args, **kwargs)
        if kwargs.get("diagnostic"):
            packets.append(packet(groups[day.day], day, modes))
            traces[day.day] = result.trace
        return result

    walk_forward.run_day = observed
    try:
        yield packets, traces
    finally:
        walk_forward.run_day = original


def validate_day(table, index, day):
    if (list(table.columns) != COLUMNS or table.isna().any().any()
            or any(table[k].dtype.kind not in "iu" for k in ("window", "minute_msk", "mode"))
            or not (table.window == index).all() or not (table.day == day.day).all()
            or not np.array_equal(table.minute_msk.to_numpy(), day.rows[:, 0])
            or not table["mode"].isin([-2, -1, 0, 1, 2]).all()):
        raise ValueError(f"Invalid or misaligned signals on {day.day}")
    return table["mode"].to_numpy()


class SavedModes:
    def __init__(self, table):
        if list(table.columns) != COLUMNS:
            raise ValueError("Unexpected signal columns")
        self.table = table
        self.offset = 0
        self.window = 0

    def apply(self, day, params):
        stop = self.offset + len(day.rows)
        modes = validate_day(self.table.iloc[self.offset:stop], self.window, day)
        self.offset = stop
        return modes


def replay(days, actions, settings, run_dir, golden, output):
    from alpha_pairs_candles.inputs import reference_config
    from alpha_pairs_candles.walk_forward import Account, replay as simulate
    signals = SavedModes(pd.read_parquet(run_dir / "signals.parquet"))
    account = Account()
    daily = []
    boundaries = []
    for index, group in enumerate(windows(days)):
        signals.window = index
        before = asdict(account)
        result = simulate(group, signals, {}, reference_config(), actions=actions, account=account,
                          spread_bps=settings["spread_bps"], diagnostic=True)
        daily.extend(result["daily"])
        account = result["account"]
        boundaries.append({"before": before, "after": asdict(account)})
    if signals.offset != len(signals.table):
        raise ValueError("Trailing signal rows")
    write_json(output / "replay.json", {"daily": daily, "boundaries": boundaries})
    for actual, expected in zip(daily, golden["daily"], strict=True):
        for key in expected:
            if actual[key] != expected[key]:
                raise ValueError(f"Parity mismatch: {expected['day']} {key}")
    for index, (actual, expected) in enumerate(zip(boundaries, golden["windows"], strict=True)):
        for key in ("before", "after"):
            if json.loads(json.dumps(actual[key])) != expected["account_" + key]:
                raise ValueError(f"Account mismatch: window {index} {key}")
    return {"days": len(daily), "windows": len(boundaries), "signal_rows": signals.offset,
            "parity": "exact", "final_marked_pl": daily[-1]["marked_pl"]}


def run(args):
    run_dir, output = resolve(args.run), resolve(args.output)
    output.mkdir(parents=True, exist_ok=False)
    info = {"schema": SCHEMA, "status": "running", "action": "replay", "pair": ["CHMF", "NLMK"]}
    write_json(output / "manifest.json", info)
    try:
        digest = sha256(run_dir / "manifest.json")
        settings, golden, manifest = reference(run_dir)
        if manifest.get("signal_schema") != SCHEMA:
            raise ValueError("Reference has no saved minute-pair modes; create a new pairs-minute-baseline run")
        sys.path.insert(0, str(ROOT / "backtests/pairs-minute/reference"))
        from alpha_pairs_candles.inputs import load_pair
        loaded = load_pair(resolve(settings["data_root"]), resolve(settings["context"]),
                           count=settings["days"], spread_bps=settings["spread_bps"],
                           include_frames=False)
        info["reference_sha256"] = digest
        for name in ("signals.parquet", "minute-traces.npz"):
            if sha256(run_dir / name) != manifest["artifacts"].get(name):
                raise ValueError("Signal or trace artifact changed: " + name)
        with observe_oos(loaded[0]) as (_, traces):
            info.update(replay(*loaded, settings, run_dir, golden, output))
        with np.load(run_dir / "minute-traces.npz", allow_pickle=False) as expected:
            if set(traces) != set(expected.files):
                raise ValueError("Execution trace dates differ")
            for day, trace in traces.items():
                original = expected[day]
                if not np.array_equal(trace, original, equal_nan=True):
                    if trace.shape != original.shape:
                        raise ValueError(f"Execution trace length or schema differs on {day}")
                    same = (trace == original) | (np.isnan(trace) & np.isnan(original))
                    row, column = np.argwhere(~same)[0]
                    raise ValueError(f"Execution mismatch on {day}, minute {int(trace[row, 0])}, column {column}")
        info["signals_sha256"] = manifest["artifacts"]["signals.parquet"]
        info["result_sha256"] = sha256(output / "replay.json")
        info["status"] = "complete"
    except Exception as error:
        info.update(status="failed", error=str(error))
        raise
    finally:
        write_json(output / "manifest.json", info)
    print(json.dumps(info, indent=2))
    return 0
