"""Compare the two predeclared entry thresholds after exact replay of both runs."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np


def read(path):
    return json.loads(path.read_text())


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def summarize(directory, name, sigma):
    run = directory / name
    manifest = read(run / "manifest.json")
    replay = read(directory / (name + "-replay") / "manifest.json")
    if (manifest["status"] != "complete" or replay.get("status") != "complete"
            or replay.get("parity") != "exact" or replay["reference_sha256"] != digest(run / "manifest.json")):
        raise ValueError(f"{name}: exact replay of this run required")
    artifacts = ("walk-forward.json", "minute-traces.npz", "summary.json", "signals.parquet")
    if name == "wide":
        artifacts += ("candidate.py",)
    if (replay["signals_sha256"] != manifest["artifacts"]["signals.parquet"]
            or replay["result_sha256"] != digest(directory / (name + "-replay") / "replay.json")):
        raise ValueError(f"{name}: replay artifacts changed")
    for file in artifacts:
        if digest(run / file) != manifest["artifacts"][file]:
            raise ValueError(f"{name}: changed {file}")
    wf = read(run / "walk-forward.json")
    dates = [(w["IS_first"], w["IS_last"], w["OOS_first"], w["OOS_last"]) for w in wf["windows"]]
    config = dict(manifest["request"]["config"])
    if (manifest["strategy_id"] != "pairs-minute-baseline" or config.pop("entry_sigma", 1.0) != sigma
            or config["trials"] != 1 or config["days"] != 341 or len(dates) != 6):
        raise ValueError(f"{name}: unexpected experiment")
    for w in wf["windows"]:
        params = w["selected_parameters"]
        if (params["lookback"], params["c_out"], params["c_in"]) != (60, 0.7, sigma):
            raise ValueError(f"{name}: unexpected OOS parameters")
    summary = read(run / "summary.json")
    inputs = [config, dates, manifest["inputs"], manifest["source_manifest"], manifest["adapter_hashes"],
              manifest["dependencies"], manifest["signal_schema"], summary["settings"]]
    # The frozen signal kernel records filled lots in columns 5:7 and positions in 11:13.
    # Keep the last position across days and WF boundaries.
    with np.load(run / "minute-traces.npz", allow_pickle=False) as traces:
        rows = np.concatenate([traces[day] for day in sorted(traces.files)])
    exposed = np.any(rows[:, 11:13] != 0, axis=1)
    return inputs, dict(entry_sigma=sigma, oos_start=dates[0][2], oos_end=dates[-1][3],
                        oos_days=summary["oos_days"],
                        openings_from_flat=int(np.sum(exposed & ~np.r_[False, exposed[:-1]])),
                        leg_fill_minutes=int(np.count_nonzero(rows[:, 5:7])),
                        commissions_rub=summary["commission_total"],
                        drawdown_rub=summary["sampled_drawdown"], marked_pnl_rub=summary["final_marked_pl"])


def compare(directory):
    first, baseline = summarize(directory, "baseline", 1.0)
    second, wide = summarize(directory, "wide", 1.5)
    if first != second:
        raise ValueError("Different inputs, execution settings, sources, dependencies or windows")
    return {"baseline": baseline, "wide": wide,
            "accept_wide": (wide["commissions_rub"] < baseline["commissions_rub"]
                            and wide["drawdown_rub"] <= baseline["drawdown_rub"]
                            and wide["marked_pnl_rub"] >= baseline["marked_pnl_rub"])}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("session", type=Path)
    args = parser.parse_args()
    result = json.dumps(compare(args.session), indent=2, allow_nan=False)
    with (args.session / "comparison.json").open("x") as output:
        output.write(result + "\n")
    print(result)
