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
    # 2026-07-28: rank_ic стал самостоятельным критерием stage-2 (строка rank_ic_val в
    # отчёте есть), поэтому больше не подменяется на rank_icir и проходит как есть
    assert aliases.get("rank_ic", "rank_ic") == "rank_ic"
    assert "rank_ic" in mod._CRIT_CHOICES
    # an unmapped name (the old-contour default) passes through unchanged
    assert aliases.get("calmar", "calmar") == "calmar"


def test_stage3_crit_aliases_resolve_new_metrics():
    mod = _load_run_stage3()
    aliases = mod._CRIT_ALIASES
    # stage3 library ranking is coherent with the evolution fitness (2026-07-23 A/B/C):
    # tk fitnesses -> wf_fitness (walk-forward OOS book net_pnl - lambda*Ulcer), ricir ->
    # rank_icir. Not calmar, whose near-zero-MDD explosion would float quasi-cash books up.
    assert aliases.get("tk_pnl_ulcer", "tk_pnl_ulcer") == "wf_fitness"
    assert aliases.get("tk_martin", "tk_martin") == "wf_fitness"
    assert aliases.get("ricir", "ricir") == "rank_icir"      # pre-existing
    assert aliases.get("calmar", "calmar") == "calmar"       # old-contour passthrough


def test_stage2_criterion_default_wired_to_alias_map():
    """The --criterion argparse default must be computed through _CRIT_ALIASES, not a
    bare os.environ read (the gap the whole-branch review found)."""
    src = (ROOT / "scripts" / "run_stage2.py").read_text()
    assert "default=_CRIT_ALIASES.get(_crit_env, _crit_env)" in src


def test_stage3_criterion_wired_to_alias_map():
    """Имя фитнеса обязано проходить через отображение, а не доезжать до ранжирования сырым.

    С 2026-07-29 отображение вызывается через resolve_criterion, потому что у книжных
    вариантов критерий зависит ещё и от книги прогона (foundation.fitness_book). Проверка
    переведена с текста строки на поведение: у неизменных вариантов результат прежний.
    """
    mod = _load_run_stage3()
    assert mod.resolve_criterion("ricir", "b1") == "rank_icir"
    assert mod.resolve_criterion("tk_pnl_ulcer", "b1") == "wf_fitness"
    assert mod.resolve_criterion("f4_ricir", "b1") == "rank_icir"
    assert mod.resolve_criterion("calmar", "b1") == "calmar"
    src = (ROOT / "scripts" / "run_stage3.py").read_text()
    assert "crit = resolve_criterion(args.criterion, fit_book)" in src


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
# C3 после П-7/П-21: у stage-3 одно окно отбора и ни одного аргмаксимума по комбайнеру
# ---------------------------------------------------------------------------

def test_stage3_selection_window_is_the_gate_window():
    src = (ROOT / "scripts" / "run_stage3.py").read_text()
    assert "ret_val.index[(ret_val.index >= GATE_START) & (ret_val.index <= GATE_END)]" in src
    assert ("wf = run_walkforward(val_panel, F_val, sim_start=GATE_START, "
            "sim_stop=GATE_END)") in src
    # the V1/V2 halves existed only for the combiner race
    assert "V1_END" not in src and "V2_START" not in src


def test_stage3_has_no_combiner_race():
    """П-21: the combiner is fixed before the run; nothing on the gate window is
    maximized over combiner arms, and the holdout lock stays in place."""
    src = (ROOT / "scripts" / "run_stage3.py").read_text()
    assert "--full-race" not in src
    assert "combiner_val_scores" not in src
    assert 'ap.add_argument("--combiner", default="equal_rank"' in src
    assert 'os.environ["ALPHA_PARTITION"] = "test"' in src


def test_gate_window_equals_the_val_window():
    """П-7/П-21: with every ALPHA_GATE_*/ALPHA_VAL_* var unset the gate window is the
    whole VAL span. Runs in a fresh subprocess with those vars stripped, so no other
    test file's env mutation or importlib.reload can leak into this result.
    """
    env = {k: v for k, v in os.environ.items()
           if not k.startswith("ALPHA_GATE") and not k.startswith("ALPHA_VAL")}
    env["PYTHONPATH"] = str(ROOT / "src")
    code = ("from foundation.splits import GATE_START, GATE_END, VAL_START, VAL_END\n"
            "assert GATE_START == VAL_START, (GATE_START, VAL_START)\n"
            "assert GATE_END == VAL_END, (GATE_END, VAL_END)\n"
            "print('ok')\n")
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                         env=env, timeout=60)
    assert out.returncode == 0, out.stdout + out.stderr
    assert out.stdout.strip() == "ok"
