"""Final-review integration fixes for the walk-forward contour (feat/wf-contour branch).

A whole-branch review found three defects that block the NEW contour
(configs/wf_contour.env sourced) from running correctly, while the OLD contour (every
ALPHA_GATE_*/ALPHA_VAL_*/ALPHA_FITNESS_METRIC env var unset) must stay byte-identical:

  C2 (run_stage2.py, run_stage3.py): ALPHA_FITNESS_METRIC=tk_pnl_ulcer/tk_martin (the new
      contour's criterion) has no entry in either script's criterion-alias map, so `crit`
      stays "tk_pnl_ulcer"/"tk_martin" and every rep[f"{crit}_val"]/wf.metrics[crit]
      lookup raises KeyError for every candidate.
  C1 (run_stage2.py): the new contour's ALPHA_GATE_START=2014-01-01 predates the frozen
      val.parquet file's own physical start (2020-01-03 on disk), so load_panel("val")
      cannot supply the 2014-2019 years the gate window asks for. Must load "train_val"
      instead whenever the gate window starts before the physical val boundary.
  C3 (run_stage3.py): the library-selection window (val_dates/v1_dates/per-candidate
      walk-forward) was driven by GATE_START/GATE_END, which the new contour repoints at
      the FIT window (2014-2021). Must be driven by VAL_START/V1_END instead so the
      library is clustered/scored on held-out VAL (2022-2023), not in-sample on FIT.

All three fixes are no-ops under the old contour. Verified below by pure-function branch
tests (C1), alias-map value tests (C2), and textual/subprocess proofs that the old and
new code paths coincide under old-contour defaults (C2, C3). No test here sets an
ALPHA_* env var or reloads a module in-process, so none of this file's own tests can
leave module-state pollution for the rest of the pytest session (the recurring hazard
flagged in .superpowers/sdd/progress.md for the earlier walk-forward-contour tasks).
"""
from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def _load_run_stage2():
    spec = importlib.util.spec_from_file_location(
        "run_stage2_under_test", ROOT / "scripts" / "run_stage2.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _load_run_stage3():
    spec = importlib.util.spec_from_file_location(
        "run_stage3_under_test", ROOT / "scripts" / "run_stage3.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ---------------------------------------------------------------------------
# C2: criterion-alias gap. stage2 admission maps tk_pnl_ulcer/tk_martin -> calmar;
# stage3 library ranking maps them -> stability (intentional divergence, point 6).
# ---------------------------------------------------------------------------

def test_stage2_crit_aliases_resolve_new_metrics():
    mod = _load_run_stage2()
    aliases = mod._CRIT_ALIASES
    assert aliases.get("tk_pnl_ulcer", "tk_pnl_ulcer") == "calmar"
    assert aliases.get("tk_martin", "tk_martin") == "calmar"
    # pre-existing aliases must survive the edit unchanged
    assert aliases.get("net_pnl", "net_pnl") == "calmar"
    assert aliases.get("martin", "martin") == "calmar"
    assert aliases.get("ricir", "ricir") == "rank_icir"
    assert aliases.get("rank_ic", "rank_ic") == "rank_icir"
    # an unmapped name (the old-contour default) passes through unchanged
    assert aliases.get("calmar", "calmar") == "calmar"


def test_stage3_crit_aliases_resolve_new_metrics():
    mod = _load_run_stage3()
    aliases = mod._CRIT_ALIASES
    # stage3 library ranking diverges from stage2 admission on purpose (user point 6,
    # 2026-07-23): the tk fitnesses order the library by STABILITY (block positivity +
    # cross-span sign consistency, tie-broken by net_pnl - lambda*Ulcer), not by calmar
    # whose near-zero-MDD explosion would float quasi-cash books to the top.
    assert aliases.get("tk_pnl_ulcer", "tk_pnl_ulcer") == "stability"
    assert aliases.get("tk_martin", "tk_martin") == "stability"
    assert aliases.get("ricir", "ricir") == "rank_icir"      # pre-existing
    assert aliases.get("calmar", "calmar") == "calmar"       # old-contour passthrough


def test_stage2_criterion_default_wired_to_alias_map():
    """The --criterion argparse default must be computed through _CRIT_ALIASES, not a
    bare os.environ read (the gap the whole-branch review found)."""
    src = (ROOT / "scripts" / "run_stage2.py").read_text()
    assert "default=_CRIT_ALIASES.get(_crit_env, _crit_env)" in src


def test_stage3_criterion_wired_to_alias_map():
    src = (ROOT / "scripts" / "run_stage3.py").read_text()
    assert "crit = _CRIT_ALIASES.get(args.criterion, args.criterion)" in src


# ---------------------------------------------------------------------------
# C1: stage-2 gate panel choice (train_val vs val)
# ---------------------------------------------------------------------------

def test_gate_panel_name_old_contour_defaults_to_val():
    mod = _load_run_stage2()
    assert mod.gate_panel_name(pd.Timestamp("2020-01-01")) == "val"
    assert mod.gate_panel_name(pd.Timestamp("2022-01-01")) == "val"


def test_gate_panel_name_new_contour_uses_train_val():
    mod = _load_run_stage2()
    assert mod.gate_panel_name(pd.Timestamp("2014-01-01")) == "train_val"
    assert mod.gate_panel_name(pd.Timestamp("2019-12-31")) == "train_val"


def test_gate_panel_name_used_at_load_site():
    """Regression fence: the helper must actually be wired into the load call, not just
    defined and left unused."""
    src = (ROOT / "scripts" / "run_stage2.py").read_text()
    assert "load_panel(gate_panel_name(GATE_START), include_warmup=True)" in src


# ---------------------------------------------------------------------------
# C3: stage-3 library-selection window (VAL_START/V1_END vs GATE_START/GATE_END)
# ---------------------------------------------------------------------------

def test_stage3_selection_window_uses_val_start_v1_end():
    src = (ROOT / "scripts" / "run_stage3.py").read_text()
    assert "val_dates = ret_val.index[ret_val.index >= VAL_START]" in src
    assert "v1_dates = val_dates[val_dates <= V1_END]" in src
    assert ("wf = run_walkforward(val_panel, F_val, sim_start=VAL_START, "
            "sim_stop=V1_END)") in src
    # the buggy lines the review found must be gone
    assert "val_dates = ret_val.index[ret_val.index >= GATE_START]" not in src
    assert "v1_dates = val_dates[val_dates <= GATE_END]" not in src
    assert ("wf = run_walkforward(val_panel, F_val, sim_start=GATE_START, "
            "sim_stop=GATE_END)") not in src


def test_stage3_combiner_race_and_test_holdout_untouched():
    """The combiner-race lines (already VAL_START/V1_END/V2_START before this fix) and
    the TEST holdout lock must be byte-identical after the C3 rewrite."""
    src = (ROOT / "scripts" / "run_stage3.py").read_text()
    assert "wf_v2 = run_walkforward(val_panel, comp_val, sim_start=V2_START)" in src
    assert "wf_v1 = run_walkforward(val_panel, comp_val, sim_start=VAL_START," in src
    assert 'os.environ["ALPHA_PARTITION"] = "test"' in src


def test_old_contour_gate_window_equals_val_window():
    """Proves the C3 rewrite is a no-op under the old contour: with every ALPHA_GATE_*/
    ALPHA_VAL_*/ALPHA_V1_END var unset, GATE_START/GATE_END and VAL_START/V1_END resolve
    to the same dates. Runs in a fresh subprocess with those vars stripped, so no other
    test file's env mutation or importlib.reload can leak into this result.
    """
    env = {k: v for k, v in os.environ.items()
           if not k.startswith("ALPHA_GATE") and not k.startswith("ALPHA_VAL")
           and k != "ALPHA_V1_END"}
    env["PYTHONPATH"] = str(ROOT / "src")
    code = ("from foundation.splits import GATE_START, GATE_END, VAL_START, V1_END\n"
            "assert GATE_START == VAL_START, (GATE_START, VAL_START)\n"
            "assert GATE_END == V1_END, (GATE_END, V1_END)\n"
            "print('ok')\n")
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                         env=env, timeout=60)
    assert out.returncode == 0, out.stdout + out.stderr
    assert out.stdout.strip() == "ok"
