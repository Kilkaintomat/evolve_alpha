"""Manual smoke driver for the wf-contour walk-forward.

Loads the real FIT panel, builds one simple cross-sectional factor (rank of
trailing 20-day returns), runs it through run_walkforward, and prints the
block/fitness metrics the wf_relaxed selection stage reads. For eyeballing a
real run only; tests/test_wf_contour_smoke.py exercises the same call with a
tiny synthetic panel instead and does not import or run this script.

Run with the wf_contour env profile sourced first (ALPHA_TRAIN_END and the
ALPHA_WF_* window sizes are read at module-import time, so the profile must be
in the shell before the interpreter starts):

    source configs/wf_contour.env
    PYTHONPATH=src .venv/bin/python scripts/wf_smoke.py
"""
from __future__ import annotations

from foundation.panel_loader import load_panel
from foundation.splits import SIM_START
from foundation.tz_walkforward import run_walkforward


def main() -> None:
    panel = load_panel("train", include_warmup=True)
    close = panel["close"].unstack("secid")
    factor_wide = close.pct_change(20, fill_method=None).rank(axis=1, pct=True)

    result = run_walkforward(panel, factor_wide, sim_start=SIM_START)
    m = result.metrics

    print(f"panel: {panel.shape}, names={close.shape[1]}")
    print(f"blocks: {len(result.blocks)}")
    print(f"calmar={m['calmar']:.3f} net_pnl={m['net_pnl']:+.3%} "
          f"pnl_ulcer_fitness={m['pnl_ulcer_fitness']:+.3f}")
    print(f"block_pos_frac={m['block_pos_frac']:.3f} "
          f"worst_block_mdd={m['worst_block_mdd']:.3f}")


if __name__ == "__main__":
    main()
