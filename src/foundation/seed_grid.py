"""Freeze a seed-calibrated MAP-Elites grid; never fit on validation/holdout data."""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from foundation.behavior_axes import AXES, load_knots, to_uniform


def grid_limits(value):
    limits = json.loads(value) if isinstance(value, str) else value
    if not isinstance(limits, list) or len(limits) != 3 or any(type(n) is not int or not 1 <= n <= 100 for n in limits):
        raise ValueError("archive_grid requires three integers in [1, 100]")
    if np.prod(limits) > 100_000:
        raise ValueError("archive_grid exceeds 100000 cells; reduce resolutions")
    return limits


def measurement(name, metrics, signal):
    raw = [float(metrics.get(axis + "_raw", np.nan)) for axis in AXES]
    if not metrics.get("is_valid") or not np.isfinite(raw).all():
        return {"seed": name, "eligible": False, "reason": "invalid score or nonfinite behavior axes"}
    # Same deterministic rank sample for every seed: insensitive to signal scale/offset.
    ranks = signal.rank(axis=1, pct=True).to_numpy().ravel()
    sketch = ranks[np.linspace(0, len(ranks) - 1, min(2048, len(ranks)), dtype=int)]
    return {"seed": name, "eligible": True, "raw": raw, "sketch": sketch}


def calibrate(records, limits, *, source=None):
    limits = grid_limits(limits)
    valid = sorted((r for r in records if r["eligible"]), key=lambda r: r["seed"])
    if not valid:
        raise ValueError("grid calibration: no eligible seeds; run preflight --evaluate and check data/coverage")
    corr = pd.DataFrame({r["seed"]: r["sketch"] for r in valid}).corr(min_periods=64).abs().to_numpy()
    representatives, groups = [], {}
    for i, record in enumerate(valid):
        clone = next((j for j in representatives if corr[i, j] >= .995 or
                      np.allclose(record["raw"], valid[j]["raw"], rtol=0, atol=1e-10)), None)
        if clone is None:
            representatives.append(i)
            groups[record["seed"]] = []
        else:
            groups[valid[clone]["seed"]].append(record["seed"])
    x = np.array([valid[i]["raw"] for i in representatives])
    n = len(x)
    # At least eight representatives for a new empirical distribution. A tiny pool
    # cannot estimate its tails: retain the shipped map and only reduce cell count.
    knots = copy.deepcopy(load_knots())
    if not knots:
        raise ValueError("grid calibration requires a valid reference behavior_knots.json")
    fallback = n < 8
    if not fallback:
        x = np.clip(x, np.quantile(x, .01, axis=0), np.quantile(x, .99, axis=0))
        knots = {"axes": list(AXES), "f1": sorted(x[:, 0].tolist()),
                 "f2_marginal": sorted(x[:, 1].tolist()), "f3": sorted(x[:, 2].tolist())}
        # Require ~8 representatives per conditional bin; ties may leave empty bins,
        # which the common transform handles with the unconditional distribution.
        bins = min(8, max(1, n // 8))
        from foundation.behavior_axes import _ecdf
        assignment = np.minimum([int(_ecdf(v, knots["f1"]) * bins) for v in x[:, 0]], bins - 1)
        knots["f2_given_1"] = [sorted(x[assignment == b, 1].tolist()) for b in range(bins)]
    budget = min(int(np.prod(limits)), max(8, 2 * n))
    resolutions = [min(2, maximum) for maximum in limits]
    while True:
        options = []
        for axis in range(3):
            candidate = resolutions.copy()
            candidate[axis] += 1
            if candidate[axis] <= limits[axis] and np.prod(candidate) <= budget:
                options.append((resolutions[axis] / limits[axis], axis, candidate))
        if not options:
            break
        resolutions = min(options)[2]
    placements = []
    for record in valid:
        u = list(to_uniform(dict(zip(AXES, record["raw"])), knots).values())
        cell = np.minimum(np.floor(np.array(u) * resolutions).astype(int), np.array(resolutions) - 1)
        placements.append({"seed": record["seed"], "raw": record["raw"], "u": u, "cell": cell.tolist()})
    knots.update(version=1, mode="seeds", limits=limits, resolutions=resolutions,
                 bounds=[[0., 1.]] * 3, frozen=True, source=source or {},
                 representative_groups=groups, effective_seeds=n,
                 fallback="reference map: fewer than 8 distinct seeds" if fallback else None,
                 winsor_quantiles=[.01, .99], clone_correlation=.995,
                 seed_placements=placements,
                 excluded=[{k: v for k, v in r.items() if k != "sketch"} for r in records if not r["eligible"]])
    knots["reference_u"] = [r["u"] for r in placements]
    knots["occupied_seed_cells"] = len({tuple(r["cell"]) for r in placements})
    return knots


def fixed_grid(limits):
    knots = copy.deepcopy(load_knots())
    if not knots:
        raise ValueError("fixed grid requires a valid reference behavior_knots.json")
    limits = grid_limits(limits)
    knots.update(version=1, mode="fixed", limits=limits, resolutions=limits,
                 bounds=[[0., 1.]] * 3, frozen=True)
    return knots


def save_grid(path, grid):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(grid, indent=2, ensure_ascii=False, allow_nan=False) + "\n")
    temp.replace(path)


def fingerprint(path):
    path = Path(path)
    grid = json.loads(path.read_text())
    return {"sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "mode": grid["mode"], "resolutions": grid["resolutions"], "limits": grid["limits"]}
