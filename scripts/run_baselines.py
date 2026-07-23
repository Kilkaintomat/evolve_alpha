"""Baseline backtests: every seed factor through the ТЗ walk-forward on the deferred TEST.

Runs each initial_programs seed (plus two reference books: equal-weight top-30 and pure
RUONIA cash) through the full ТЗ protocol on the 2024+ holdout — 70/30/30 walk-forward with
per-window val tuning, long-only top-K with cash, T+1 fills, 0.03% fee — and writes a ranked
summary to experiments/baselines_test/. Requires explicit intent to touch the deferred
sample: the caller sanctions it (ALPHA_PARTITION is set here).
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "alpha_factors"))

from foundation.panel_loader import load_panel
from foundation.splits import TEST_START
from foundation.holdout_lock import sanction_holdout_open
from foundation.tz_walkforward import FULL_GRID, run_walkforward

SEED_DIR = ROOT / "src" / "alpha_factors" / "initial_programs"
OUT_DIR = ROOT / "experiments" / "baselines_test"


def _entrypoint(path: Path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.entrypoint


def main() -> None:
    sanction_holdout_open("run_baselines")          # fail-closed: needs ALPHA_HOLDOUT_OK=1
    os.environ["ALPHA_PARTITION"] = "test"          # deferred sample, sanctioned by the user
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    panel = load_panel("test", include_warmup=True)
    ret = panel["ret"].unstack("secid")

    factors: dict[str, pd.DataFrame] = {}
    for path in sorted(SEED_DIR.glob("seed_*.py"), key=lambda p: int(p.stem.split("_")[1])):
        try:
            F = _entrypoint(path)(panel)
            factors[path.stem] = F.unstack("secid") if isinstance(F, pd.Series) else F
        except Exception as exc:  # noqa: BLE001
            print(f"SKIP {path.stem}: {exc!r:.80}")

    # reference books: equal-weight top-30 (constant scores -> stable composition) and cash
    factors["baseline_equal_weight"] = pd.DataFrame(1.0, index=ret.index, columns=ret.columns) \
        .where(ret.notna())
    factors["baseline_cash_ruonia"] = pd.DataFrame(np.nan, index=ret.index, columns=ret.columns)

    rows = []
    for name, F in factors.items():
        t0 = time.time()
        try:
            wf = run_walkforward(panel, F, sim_start=TEST_START, grid=FULL_GRID,
                                 price_basis="close")
            m = wf.metrics
            rows.append({"name": name, **{k: round(float(v), 4) for k, v in m.items()}})
            wf.daily["equity"].to_csv(OUT_DIR / f"equity_{name}.csv")
            print(f"{name:26s} calmar={m['calmar']:+.2f} sharpe={m['sharpe']:+.2f} "
                  f"pnl={m['net_pnl']:+.1%} mdd={m['max_drawdown']:.1%} ({time.time()-t0:.0f}s)")
        except Exception as exc:  # noqa: BLE001
            rows.append({"name": name, "error": repr(exc)[:100]})
            print(f"FAIL {name}: {exc!r:.80}")

    df = pd.DataFrame(rows).sort_values("calmar", ascending=False, na_position="last")
    df.to_json(OUT_DIR / "baselines_test.json", orient="records", indent=2)
    lines = [f"# Baselines on the deferred TEST ({TEST_START.date()}+), ТЗ walk-forward, close basis",
             "", df.to_markdown(index=False)]
    (OUT_DIR / "SUMMARY.md").write_text("\n".join(lines) + "\n")
    print(f"\nwrote {OUT_DIR}/SUMMARY.md ({len(df)} rows)")


if __name__ == "__main__":
    main()
