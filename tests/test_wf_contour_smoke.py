"""Task 6: FIT/VAL/TEST env profile + walk-forward smoke driver.

Two independent checks, neither of which mutates the process environment or
reloads a module (Task 4's fix established call-time kwargs over env+reload to
avoid module-state pollution across the test process; this file follows the
same discipline):

1. `run_walkforward` (Tasks 1-4's machinery) exposes every metric the
   wf_relaxed selection stage needs, on a tiny synthetic panel with window
   sizes driven entirely by call-time kwargs (mini_train=/val=/minitest=/
   step=). This is a regression lock on the contract scripts/wf_smoke.py and
   the wf_relaxed gate depend on; it needs no new source change and is
   expected to already pass under Tasks 1-4's implementation.
2. `configs/wf_contour.env` is a static, sourceable profile carrying the exact
   FIT 2014-2021 / VAL 2022-2023 / TEST 2024+ env vars for the new contour.
   This test only reads and parses the file as text; it never sets an env var
   or imports foundation.splits/tz_walkforward for this part.
"""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd

import foundation.tz_walkforward as w

REPO_ROOT = Path(__file__).resolve().parent.parent
ENV_FILE = REPO_ROOT / "configs" / "wf_contour.env"

_EXPORT_RE = re.compile(r"^export\s+([A-Za-z_][A-Za-z0-9_]*)=(\S+)\s*$")

EXPECTED_ENV: dict[str, str] = {
    "ALPHA_TRAIN_END": "2021-12-31",
    "ALPHA_VAL_START": "2022-01-01",
    "ALPHA_VAL_END": "2023-12-31",
    "ALPHA_V1_END": "2022-12-31",
    "ALPHA_V2_START": "2023-01-01",
    "ALPHA_GATE_START": "2014-01-01",
    "ALPHA_GATE_END": "2021-12-31",
    "ALPHA_WF_LOOKBACK": "252",
    "ALPHA_WF_TEST": "63",
    "ALPHA_WF_STEP": "63",
    "ALPHA_FITNESS_METRIC": "tk_pnl_ulcer",
    "ALPHA_ULCER_LAMBDA": "12.4",
}


def _mk_panel(n_bars=90, n_names=4, price=100.0, ruonia=0.0, seed=6):
    """(begin, secid) panel with the columns build_tz_data reads; adapted from
    tests/test_wf_block_consistency.py:_mk_panel."""
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2019-01-07", periods=n_bars, freq="B")
    cols = [f"S{i}" for i in range(n_names)]
    px = pd.DataFrame(price * np.exp(np.cumsum(rng.normal(0, 0.005, (n_bars, n_names)), axis=0)),
                      index=dates, columns=cols)
    long_px = px.stack()
    long_px.index.names = ["begin", "secid"]
    pan = pd.DataFrame({"close": long_px, "adj_close": long_px, "dividend": 0.0,
                        "shares_factor": 1.0, "ruonia": ruonia,
                        "ret": long_px.groupby(level="secid").pct_change()})
    return pan, px


def _flat_factor(px, top):
    """Constant scores: top `top` names always selected (tests/test_tz_sim.py)."""
    f = pd.DataFrame(np.nan, index=px.index, columns=px.columns)
    for i, c in enumerate(px.columns):
        f[c] = float(len(px.columns) - i) if i < top else 0.0
    return f


def _parse_export_lines(path: Path) -> dict[str, str]:
    """Extract `export KEY=VALUE` pairs from a sourceable env-profile file.

    Pure text parsing. The file is never executed, sourced, or passed to a
    shell.
    """
    found: dict[str, str] = {}
    for line in path.read_text().splitlines():
        m = _EXPORT_RE.match(line.strip())
        if m:
            found[m.group(1)] = m.group(2)
    return found


class TestWalkforwardContourMetrics:
    """Regression lock: run_walkforward's public contract covers everything
    scripts/wf_smoke.py prints and the wf_relaxed gate (Task 5) reads."""

    def test_metrics_and_at_least_three_blocks(self):
        pan, px = _mk_panel()
        factor_wide = _flat_factor(px, 2)

        result = w.run_walkforward(pan, factor_wide, sim_start=px.index[0],
                                    mini_train=10, val=10, minitest=10, step=10)

        assert len(result.blocks) >= 3

        for key in ("pnl_ulcer_fitness", "block_pos_frac", "worst_block_mdd"):
            assert key in result.metrics

        assert 0.0 <= result.metrics["block_pos_frac"] <= 1.0
        assert result.metrics["worst_block_mdd"] >= 0.0
        assert np.isfinite(result.metrics["pnl_ulcer_fitness"])


class TestWfContourEnvProfile:
    """configs/wf_contour.env is parsed as plain text; no env mutation, no
    module reload, no subprocess/source."""

    def test_file_exists(self):
        assert ENV_FILE.exists(), f"{ENV_FILE} not found"

    def test_exports_exactly_the_expected_keys_and_values(self):
        found = _parse_export_lines(ENV_FILE)
        assert found == EXPECTED_ENV
