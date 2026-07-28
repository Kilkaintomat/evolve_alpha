"""Конъюнкция допуска stage-2: наборы порогов и гейт по тест-окнам.

Состояние после правок П-6, П-9, П-10 отчёта об аудите (2026-07-28):

  * stability_full_pass (cross_span_ic_stability, "stab9y") жёсткая при ЛЮБОМ
    наборе порогов. Допуск идёт по модулю t (П-6), а модуль пропускает
    кандидатов, меняющих знак между окнами; привязывает требуемый знак к
    направлению на окне допуска именно cross_span_ic_stability, поэтому две
    правки идут парой;
  * block_consistency_gate требует только доли прибыльных тест-окон
    (block_pos_frac >= ALPHA_BLOCK_POS_MIN). Абсолютный потолок просадки блока
    убран в диагностику (П-10): на exp_20 объявленные 0.35 лежали ниже минимума
    наблюдённого распределения (0.317) и обнуляли допуск целиком;
  * deflated_sharpe, rank_autocorr, ICIR-tripwire, fit_consistency и mdd_gate
    считаются и попадают в отчёт, но в конъюнкцию не входят (П-9: маржинальный
    отсев ноль на всех разобранных архивах).

pool.gate_regime_admit(rep, gates=...) is the single function that folds the
regime-conditional hard gates on top of factor_gate_report's preset-independent
base battery (|t_NW| и внутриоконная IC-стабильность, already in
rep["admissible"]). run_stage2.py's per-candidate loop calls this same
function, so production and this test share one admission decision instead of
two independently maintained copies of the conjunction.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from factor_research.pool import (
    ALPHA_BLOCK_POS_MIN,
    ALPHA_WORST_BLOCK_MDD,
    block_consistency_gate,
    factor_gate_report,
    fit_consistency_gate,
    gate_regime_admit,
    mdd_gate,
)

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import run_stage2  # noqa: E402


def _rep(*, stab9y_pass: bool, block_pos_frac: float, worst_block_mdd: float) -> dict:
    """A gate-report row shaped exactly like what run_stage2.py's per-candidate
    loop hands to gate_regime_admit: factor_gate_report's output (admissible,
    leak_ok, block_pos_frac/worst_block_mdd/block_consistency_pass when the
    walk-forward's block metrics were passed in) plus cross_span_ic_stability's
    stability_full_pass and fit_consistency_gate's fit_consistency_pass, both
    merged in by the caller before the admission decision.

    admissible=True / leak_ok=True stand in for the preset-independent base
    battery (t-stat, DSR, autocorr, tripwires, within-V1 IC stability) -- out
    of this task's scope, and identical for every candidate below by
    construction, matching the brief's "passes t/dsr" premise for candidate A.

    fit_consistency_pass and block_consistency_pass are REAL calls into the
    real gate functions (fit_cal=0.20 > 0; the given block metrics against the
    real env-floor defaults) -- not mocked. stability_full_pass is supplied
    directly: reproducing cross_span_ic_stability's own 9-yr sign-stability
    arithmetic would need multi-year synthetic IC series that exercise a prior
    task's gate, not this one. What Task 5 changes is whether wf_relaxed
    treats an already-computed stability_full_pass as a hard requirement, and
    that is exercised for real via gate_regime_admit.
    """
    return {
        "admissible": True,
        "leak_ok": True,
        "fit_consistency_pass": fit_consistency_gate({"calmar": 0.20}),
        "mdd_gate_pass": mdd_gate({"mdd": 0.10}),  # 10% FIT DD, under the 20% ceiling
        "stability_full_pass": stab9y_pass,
        "block_pos_frac": block_pos_frac,
        "worst_block_mdd": worst_block_mdd,
        "block_consistency_pass": block_consistency_gate(
            {"block_pos_frac": block_pos_frac, "worst_block_mdd": worst_block_mdd}),
    }


class TestWfRelaxedGatePreset:
    def test_strong_consistent_candidate_admitted_under_wf_relaxed(self):
        rep_a = _rep(stab9y_pass=True, block_pos_frac=0.7, worst_block_mdd=0.2)
        assert rep_a["fit_consistency_pass"] is True
        assert rep_a["block_consistency_pass"] is True
        assert gate_regime_admit(rep_a, gates="wf_relaxed") is True

    def test_weak_stability_candidate_rejected_under_wf_relaxed(self):
        """Candidate B: identical to A except stab9y=0.5 (below the 0.6 floor) --
        must be rejected because wf_relaxed makes stab9y a hard gate."""
        rep_b = _rep(stab9y_pass=False, block_pos_frac=0.7, worst_block_mdd=0.2)
        assert gate_regime_admit(rep_b, gates="wf_relaxed") is False

    def test_same_weak_stability_candidate_rejected_under_research_relaxed(self):
        """П-6: stab9y стала жёсткой при любом наборе порогов, поэтому кандидат B
        отсеивается и на research_relaxed. До правки набор порогов решал, смотрят
        на неё или нет; теперь двусторонний допуск по модулю t обязан идти в паре
        с привязкой знака к направлению на окне допуска."""
        rep_b = _rep(stab9y_pass=False, block_pos_frac=0.7, worst_block_mdd=0.2)
        assert gate_regime_admit(rep_b, gates="research_relaxed") is False

    def test_weak_stability_candidate_also_rejected_under_paper_strict(self):
        """Regression: paper_strict already hard-gated stab9y before Task 5;
        the refactor that introduced gate_regime_admit must not change that."""
        rep_b = _rep(stab9y_pass=False, block_pos_frac=0.7, worst_block_mdd=0.2)
        assert gate_regime_admit(rep_b, gates="paper_strict") is False

    def test_weak_stability_candidate_rejected_under_ensemble(self):
        """Тот же кандидат B на самом мягком наборе порогов: stab9y безусловна."""
        rep_b = _rep(stab9y_pass=False, block_pos_frac=0.7, worst_block_mdd=0.2)
        assert gate_regime_admit(rep_b, gates="ensemble") is False

    def test_inconsistent_blocks_rejected_under_wf_relaxed_even_with_strong_stability(self):
        """Same as A (stab9y passes) but the walk-forward's own blocks are
        inconsistent: доля прибыльных тест-окон 0.40 ниже пола 0.55. wf_relaxed's
        block-consistency gate, not stab9y, must reject it; research_relaxed
        and paper_strict never look at block-consistency at all."""
        rep_c = _rep(stab9y_pass=True, block_pos_frac=0.40, worst_block_mdd=0.20)
        assert rep_c["block_consistency_pass"] is False
        assert gate_regime_admit(rep_c, gates="wf_relaxed") is False
        assert gate_regime_admit(rep_c, gates="research_relaxed") is True
        assert gate_regime_admit(rep_c, gates="paper_strict") is True


class TestBlockConsistencyGate:
    def test_env_floor_defaults(self):
        assert ALPHA_BLOCK_POS_MIN == pytest.approx(0.55)
        assert ALPHA_WORST_BLOCK_MDD == pytest.approx(0.35)

    def test_passes_at_defaults(self):
        assert block_consistency_gate({"block_pos_frac": 0.7, "worst_block_mdd": 0.2}) is True

    def test_rejects_below_pos_frac_floor(self):
        assert block_consistency_gate({"block_pos_frac": 0.50, "worst_block_mdd": 0.10}) is False

    def test_deep_block_drawdown_no_longer_rejects(self):
        """П-10: абсолютный потолок просадки блока убран из условия."""
        assert block_consistency_gate({"block_pos_frac": 0.90,
                                       "worst_block_mdd": 0.40}) is True

    def test_explicit_absolute_ceiling_still_available(self):
        assert block_consistency_gate({"block_pos_frac": 0.90, "worst_block_mdd": 0.40},
                                      max_worst_block_mdd=0.35) is False

    def test_ceiling_relative_to_the_benchmark_book(self):
        """Альтернатива из П-10: потолок задаётся просадкой равновзвешенной
        вселенной на том же худшем блоке, а не абсолютным числом."""
        m = {"block_pos_frac": 0.90, "worst_block_mdd": 0.40}
        assert block_consistency_gate(m, benchmark_worst_block_mdd=0.45) is True
        assert block_consistency_gate(m, benchmark_worst_block_mdd=0.35) is False

    def test_boundary_values_pass(self):
        """>= and <=, not strict, matching fit_consistency_gate's own convention
        of a plain floor/ceiling comparison."""
        assert block_consistency_gate({"block_pos_frac": 0.55, "worst_block_mdd": 0.35}) is True

    def test_fails_closed_on_missing_metrics(self):
        assert block_consistency_gate({}) is False

    def test_fails_closed_on_non_numeric(self):
        assert block_consistency_gate({"block_pos_frac": "n/a", "worst_block_mdd": 0.1}) is False

    def test_missing_worst_mdd_is_fine_without_a_ceiling(self):
        """Диагностическая величина может отсутствовать: условие её не требует."""
        assert block_consistency_gate({"block_pos_frac": 0.70}) is True


class TestMddGate:
    def test_env_default_is_20pct(self):
        from factor_research.pool import ALPHA_MAX_MDD
        assert ALPHA_MAX_MDD == pytest.approx(0.20)

    def test_passes_under_ceiling(self):
        assert mdd_gate({"mdd": 0.15}) is True

    def test_boundary_passes(self):
        assert mdd_gate({"mdd": 0.20}) is True

    def test_rejects_above_ceiling(self):
        assert mdd_gate({"mdd": 0.26}) is False

    def test_fails_closed_on_missing_or_non_numeric(self):
        assert mdd_gate({}) is False
        assert mdd_gate({"mdd": "n/a"}) is False
        assert mdd_gate({"mdd": float("nan")}) is False

    def test_admission_no_longer_depends_on_it(self):
        """П-9: потолок просадки окна обучения выведен в диагностику.

        При 0.20 он отсекал почти всех (фактическая просадка от 0.193 до 0.418 при
        медиане 0.316), при 0.40 почти никого; величина разделяла прогон и
        не-прогон, а не кандидатов. Функция считается и пишется в отчёт, но допуск
        от неё не зависит."""
        rep = _rep(stab9y_pass=True, block_pos_frac=0.7, worst_block_mdd=0.2)
        rep["mdd_gate_pass"] = mdd_gate({"mdd": 0.30})
        assert rep["mdd_gate_pass"] is False
        for regime in ("research_relaxed", "ensemble", "paper_strict", "wf_relaxed"):
            assert gate_regime_admit(rep, gates=regime) is True, regime

    def test_fit_consistency_is_diagnostic_too(self):
        rep = _rep(stab9y_pass=True, block_pos_frac=0.7, worst_block_mdd=0.2)
        rep["fit_consistency_pass"] = fit_consistency_gate({"calmar": -0.20})
        assert rep["fit_consistency_pass"] is False
        assert gate_regime_admit(rep, gates="research_relaxed") is True


def _mini_gate_inputs(n_bars: int = 250, n_stocks: int = 5, seed: int = 7):
    """Minimal synthetic (F_wide, resid_wide, ls_returns) for factor_gate_report.

    Not engineered to pass any particular statistical gate -- these tests only
    check the Task 5 block-metric pass-through, which is independent of
    whatever ic_tstat_pass/dsr_pass/etc. land on for this random panel.
    """
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2020-01-01", periods=n_bars, freq="B")
    cols = [f"s{i}" for i in range(n_stocks)]
    F = pd.DataFrame(rng.normal(0, 1, (n_bars, n_stocks)), index=dates, columns=cols)
    resid = pd.DataFrame(rng.normal(0, 0.01, (n_bars, n_stocks)), index=dates, columns=cols)
    ls_returns = rng.normal(0, 0.01, n_bars)
    return F, resid, ls_returns


class TestFactorGateReportBlockSurfacing:
    """Task 5: factor_gate_report exposes block_pos_frac/worst_block_mdd (and the
    derived block_consistency_pass) on its report dict ONLY when both are passed
    in -- every existing caller that omits them keeps pre-Task-5 output exactly."""

    def test_block_fields_absent_when_not_passed(self):
        F, resid, ls = _mini_gate_inputs()
        report = factor_gate_report(F, resid, ls_returns=ls, n_trials=2)
        assert "block_pos_frac" not in report
        assert "worst_block_mdd" not in report
        assert "block_consistency_pass" not in report

    def test_block_fields_surfaced_when_passed(self):
        F, resid, ls = _mini_gate_inputs()
        report = factor_gate_report(F, resid, ls_returns=ls, n_trials=2,
                                    block_pos_frac=0.7, worst_block_mdd=0.2)
        assert report["block_pos_frac"] == pytest.approx(0.7)
        assert report["worst_block_mdd"] == pytest.approx(0.2)
        assert report["block_consistency_pass"] is True

    def test_block_fields_reflect_failing_metrics(self):
        F, resid, ls = _mini_gate_inputs()
        report = factor_gate_report(F, resid, ls_returns=ls, n_trials=2,
                                    block_pos_frac=0.40, worst_block_mdd=0.50)
        assert report["block_consistency_pass"] is False


class TestRequireBlockMetricBookGuard:
    """The block-consistency gate needs block_pos_frac and worst_block_mdd. A
    book layer that does not emit them would make block_consistency_pass False
    for every candidate, so the gate would admit nothing with no message
    (Task 5 report, Concern 2). run_stage2.require_block_metric_book is the
    startup guard that fails loudly instead, before any per-candidate work.

    Contract change 2026-07-28: the top-k layer now emits both fields
    (stage2_book.topk_v1_book splits its own equity path into test windows), so
    the guard keys off the layer's declared capability rather than naming topk.
    The old behaviour, `wf_relaxed` + `topk` raising SystemExit, is gone on
    purpose: that combination is the production one and is now legal.

    `book` here is the resolved stage2 book LAYER ("tz"/"topk"), the return
    value of stage2_book(), not the long/long_short selection book."""

    def test_wf_relaxed_with_topk_book_is_now_legal(self):
        run_stage2.require_block_metric_book("wf_relaxed", "topk")

    def test_wf_relaxed_with_tz_book_does_not_raise(self):
        run_stage2.require_block_metric_book("wf_relaxed", "tz")

    def test_research_relaxed_with_topk_book_does_not_raise(self):
        run_stage2.require_block_metric_book("research_relaxed", "topk")

    def test_paper_strict_with_topk_book_does_not_raise(self):
        run_stage2.require_block_metric_book("paper_strict", "topk")

    def test_ensemble_with_topk_book_does_not_raise(self):
        run_stage2.require_block_metric_book("ensemble", "topk")

    def test_book_without_block_metrics_still_raises(self):
        """A layer added later is absent from BOOKS_WITH_BLOCK_METRICS, so it
        keeps exiting loudly instead of gating on values it never produced."""
        with pytest.raises(SystemExit, match="future_layer"):
            run_stage2.require_block_metric_book("wf_relaxed", "future_layer")

    def test_explicit_flag_also_requires_the_capability(self):
        with pytest.raises(SystemExit, match="--block-consistency"):
            run_stage2.require_block_metric_book("research_relaxed", "future_layer",
                                                 True)

    def test_flag_off_never_checks_the_book(self):
        run_stage2.require_block_metric_book("research_relaxed", "future_layer", False)


class TestBlockConsistencyFlag:
    """--block-consistency makes the per-window gate hard under ANY preset.

    The production runs use research_relaxed, under which block consistency was
    diagnostic-only, so requiring per-window stability used to mean also taking
    wf_relaxed's multiplicity thresholds. The flag separates the two."""

    def test_flag_rejects_inconsistent_blocks_under_research_relaxed(self):
        rep = _rep(stab9y_pass=True, block_pos_frac=0.40, worst_block_mdd=0.20)
        assert gate_regime_admit(rep, gates="research_relaxed") is True
        assert gate_regime_admit(rep, gates="research_relaxed",
                                 block_consistency=True) is False

    def test_flag_keeps_a_deep_single_window_drawdown(self):
        """П-10: глубокая просадка одного тест-окна больше не отсеивает — она
        определяется рынком окна, а не ранжированием, и остаётся диагностикой."""
        rep = _rep(stab9y_pass=True, block_pos_frac=0.90, worst_block_mdd=0.50)
        assert gate_regime_admit(rep, gates="research_relaxed",
                                 block_consistency=True) is True

    def test_flag_keeps_a_consistent_candidate(self):
        rep = _rep(stab9y_pass=True, block_pos_frac=0.70, worst_block_mdd=0.20)
        assert gate_regime_admit(rep, gates="research_relaxed",
                                 block_consistency=True) is True

    def test_flag_adds_the_block_gate_only(self):
        # Флаг добавляет ровно гейт по тест-окнам; stab9y и без него жёсткая (П-6).
        rep_ok = _rep(stab9y_pass=True, block_pos_frac=0.70, worst_block_mdd=0.20)
        rep_bad = _rep(stab9y_pass=False, block_pos_frac=0.70, worst_block_mdd=0.20)
        assert gate_regime_admit(rep_ok, gates="research_relaxed",
                                 block_consistency=True) is True
        assert gate_regime_admit(rep_bad, gates="research_relaxed") is False
        assert gate_regime_admit(rep_bad, gates="wf_relaxed") is False

    def test_default_stays_off(self):
        rep = _rep(stab9y_pass=True, block_pos_frac=0.40, worst_block_mdd=0.20)
        assert gate_regime_admit(rep, gates="research_relaxed") is True

    def test_flag_is_a_noop_where_the_gate_is_already_hard(self):
        rep = _rep(stab9y_pass=True, block_pos_frac=0.40, worst_block_mdd=0.20)
        assert gate_regime_admit(rep, gates="wf_relaxed") is False
        assert gate_regime_admit(rep, gates="wf_relaxed",
                                 block_consistency=True) is False


def test_launcher_refuses_the_walkforward_flags():
    """The launcher must reject --walkforward / --wf-* instead of silently ignoring them.

    Disabled 2026-07-28 (scripts/audit_wf_geometry.py, scripts/audit_walkforward.py):
    changing the geometry left the candidate order almost intact (Spearman +0.81..+0.92)
    while shifting the metric level, and the block-consistency gate on the 2022-2023
    selection span is decided by one window, 2022-01-03..2022-03-29, where every one of
    exp_20's 194 candidates takes its deepest drawdown. Old command lines from the logs
    must fail loudly rather than run with a different meaning."""
    root = Path(__file__).resolve().parents[1]
    run_sh = (root / "scripts" / "run_alpha.sh").read_text()
    postrun_sh = (root / "scripts" / "postrun_alpha.sh").read_text()
    assert "--walkforward|--wf-lookback|--wf-test)" in run_sh
    assert 'die "ключ $1 отключён' in run_sh
    # the automatic wiring is commented out, not deleted, so the decision is auditable
    assert '# [ "$WF" = 1 ] && POSTRUN_ARGV+=(--block-consistency' in run_sh
    # the gate itself stays reachable from the manual post-run entry point
    assert "--block-consistency) BLOCK_CONSISTENCY=1" in postrun_sh
    assert 'STAGE2_EXTRA+=(--block-consistency)' in postrun_sh
    assert '"${STAGE2_EXTRA[@]}"' in postrun_sh


def test_fallback_respects_block_consistency():
    """--allow-fallback must not resurrect candidates the stability gate failed.

    Observed on the exp_20 smoke run: the hard gates admitted nobody, the fallback took
    the top 15 by NW t-stat, and factors marked failed in the wf_blocks column (fd727880
    at 0.89/0.40 against a 0.35 ceiling) came out admitted anyway. The fallback still
    guarantees a non-empty library, it just draws from per-window-stable candidates."""
    src = (Path(__file__).resolve().parents[1] / "scripts" / "run_stage2.py").read_text()
    fallback = src[src.index("if args.allow_fallback:"):src.index('mode = "soft-fallback"')]
    assert "args.block_consistency" in fallback
    assert 'block_consistency_pass' in fallback
    # the filter must run BEFORE the top-N cut, otherwise it only trims an already
    # truncated list and the library silently shrinks below --fallback-top
    assert fallback.index("block_consistency_pass") < fallback.index("clean_rows.sort")


def test_postrun_still_takes_the_geometry_explicitly():
    """The manual post-run entry point keeps its geometry arguments.

    postrun_alpha.sh is a documented standalone entry point. Called on its own
    with --block-consistency and no ALPHA_WF_* in the environment, the gate
    would judge candidates on the default 30-bar windows while the fitness that
    produced the archive used something else, and nothing would say so. The
    launcher no longer passes these (see test_launcher_refuses_the_walkforward_flags),
    so the arguments and the log line are the only way to keep the two in step."""
    root = Path(__file__).resolve().parents[1]
    postrun_sh = (root / "scripts" / "postrun_alpha.sh").read_text()
    assert '--wf-lookback)   WF_LOOKBACK="${2:-}"' in postrun_sh
    assert '--wf-test)       WF_TEST="${2:-}"' in postrun_sh
    assert 'export ALPHA_WF_LOOKBACK="$WF_LOOKBACK"' in postrun_sh
    assert 'export ALPHA_WF_TEST="$WF_TEST" ALPHA_WF_STEP="$WF_TEST"' in postrun_sh
    # the resolved geometry is logged, so a fitness/gate mismatch is visible
    assert "окна walk-forward" in postrun_sh
    # the caveat that took the gate off the automatic path is documented where it is used
    assert "2022-01-03..2022-03-29" in postrun_sh
