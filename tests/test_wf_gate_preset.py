"""Конъюнкция допуска stage-2: наборы порогов и безусловные жёсткие гейты.

Состояние после правок П-6, П-9 отчёта об аудите (2026-07-28) и чистки
2026-08-13:

  * stability_full_pass (cross_span_ic_stability, "stab9y") жёсткая при ЛЮБОМ
    наборе порогов. Допуск идёт по модулю t (П-6), а модуль пропускает
    кандидатов, меняющих знак между окнами; привязывает требуемый знак к
    направлению на окне допуска именно cross_span_ic_stability;
  * deflated_sharpe и rank_autocorr считаются и попадают в отчёт, но в
    конъюнкцию не входят (П-9);
  * гейты блочной устойчивости (block_consistency), Calmar окна обучения
    (fit_consistency) и ICIR-растяжка удалены из кода совсем (2026-08-13)
    вместе с пресетом wf_relaxed и ключом --block-consistency. Требования по
    просадке окна обучения в контуре нет с 2026-07-28.

pool.gate_regime_admit(rep, gates=...) is the single function that folds the
unconditional hard gates (leak_ok, stab9y) on top of factor_gate_report's
preset-independent base battery (|t_NW| и внутриоконная IC-стабильность —
атомарные поля ic_tstat_pass / stability_pass). С 10.09.2026 множество полей
берётся из factor_research.gate_registry, того же реестра, из которого отчёт
печатает роли. run_stage2.py's per-candidate loop calls this same function, so
production and this test share one admission decision instead of two
independently maintained copies of the conjunction.
"""
from __future__ import annotations

import sys
from pathlib import Path

from factor_research.pool import gate_regime_admit

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import run_stage2  # noqa: E402,F401  (importability guard: the script must parse)

PRESETS = ("research_relaxed", "ensemble", "paper_strict", "strong")
BASE_PRESETS = ("research_relaxed", "ensemble", "paper_strict")


def _rep(*, stab9y_pass: bool = True, admissible: bool = True,
         leak_ok: bool = True, hlz_pass: bool = True, autocorr_pass: bool = True,
         sign_agreement_pass: bool = True) -> dict:
    """A gate-report row shaped like what run_stage2.py's per-candidate loop
    hands to gate_regime_admit: factor_gate_report's output plus
    cross_span_ic_stability's stability_full_pass merged in by the caller.
    hlz/autocorr/sign_agreement are hard under strong only."""
    # С 10.09.2026 конъюнкция читает атомарные поля из реестра
    # (factor_research.gate_registry), а не составное admissible: базовая батарея
    # = ic_tstat_pass ∧ stability_pass (плоско). admissible остаётся полем отчёта.
    return {"admissible": admissible, "ic_tstat_pass": admissible,
            "stability_pass": admissible, "leak_ok": leak_ok,
            "stability_full_pass": stab9y_pass, "hlz_pass": hlz_pass,
            "autocorr_pass": autocorr_pass,
            "sign_agreement_pass": sign_agreement_pass}


class TestAdmissionConjunction:
    def test_clean_candidate_admitted_under_every_preset(self):
        for regime in PRESETS:
            assert gate_regime_admit(_rep(), gates=regime) is True, regime

    def test_weak_stab9y_rejected_under_every_preset(self):
        """П-6: stab9y жёсткая при любом наборе порогов. До правки набор порогов
        решал, смотрят на неё или нет; теперь двусторонний допуск по модулю t
        обязан идти в паре с привязкой знака к направлению на окне допуска."""
        for regime in PRESETS:
            assert gate_regime_admit(_rep(stab9y_pass=False),
                                     gates=regime) is False, regime

    def test_leak_rejected_under_every_preset(self):
        for regime in PRESETS:
            assert gate_regime_admit(_rep(leak_ok=False), gates=regime) is False, regime

    def test_failed_base_battery_rejected_under_every_preset(self):
        for regime in PRESETS:
            assert gate_regime_admit(_rep(admissible=False),
                                     gates=regime) is False, regime

    def test_missing_fields_fail_closed(self):
        assert gate_regime_admit({}, gates="ensemble") is False


class TestStrongPreset:
    """strong (2026-08-13) добавляет к конъюнкции HLZ, автокорреляцию и совпадение
    знака хвостов; в остальных пресетах эти поля остаются диагностикой."""

    def test_strong_admits_a_fully_clean_candidate(self):
        assert gate_regime_admit(_rep(), gates="strong") is True

    def test_failed_hlz_rejects_only_under_strong(self):
        rep = _rep(hlz_pass=False)
        assert gate_regime_admit(rep, gates="strong") is False
        for regime in BASE_PRESETS:
            assert gate_regime_admit(rep, gates=regime) is True, regime

    def test_failed_autocorr_rejects_only_under_strong(self):
        rep = _rep(autocorr_pass=False)
        assert gate_regime_admit(rep, gates="strong") is False
        for regime in BASE_PRESETS:
            assert gate_regime_admit(rep, gates=regime) is True, regime

    def test_failed_sign_agreement_rejects_only_under_strong(self):
        rep = _rep(sign_agreement_pass=False)
        assert gate_regime_admit(rep, gates="strong") is False
        for regime in BASE_PRESETS:
            assert gate_regime_admit(rep, gates=regime) is True, regime

    def test_missing_strong_fields_fail_closed(self):
        rep = _rep()
        for key in ("hlz_pass", "autocorr_pass", "sign_agreement_pass"):
            broken = {k: v for k, v in rep.items() if k != key}
            assert gate_regime_admit(broken, gates="strong") is False, key

    def test_strong_preset_thresholds(self):
        """Пороги пресета в run_stage2: FDR 0.15, roll 0.6, t 2.0, autocorr 0.7."""
        src = (Path(__file__).resolve().parents[1] / "scripts"
               / "run_stage2.py").read_text()
        block = src[src.index('"strong": {'):]
        block = block[:block.index("}")]
        assert '"fdr_q": 0.15' in block
        assert '"stability_roll_frac": 0.6' in block
        assert '"tstat_gate": 2.0' in block
        assert '"autocorr_gate": 0.7' in block


class TestRemovedGatesAreGone:
    """2026-08-13: блочная устойчивость, fit-consistency и ICIR-растяжка удалены
    из кода совсем, а не выведены в диагностику."""

    def test_gate_functions_are_gone(self):
        import factor_research.pool as pool
        for name in ("block_consistency_gate", "fit_consistency_gate",
                     "ALPHA_BLOCK_POS_MIN", "ALPHA_WORST_BLOCK_MDD"):
            assert not hasattr(pool, name), name

    def test_wf_relaxed_preset_is_gone(self):
        src = (Path(__file__).resolve().parents[1] / "scripts"
               / "run_stage2.py").read_text()
        assert '"wf_relaxed"' not in src

    def test_block_consistency_flag_is_gone(self):
        root = Path(__file__).resolve().parents[1] / "scripts"
        # the argparse registration, not a docstring mention of the removal
        assert '"--block-consistency"' not in (root / "run_stage2.py").read_text()
        postrun = [ln for ln in (root / "postrun_alpha.sh").read_text().splitlines()
                   if not ln.lstrip().startswith("#")]
        assert "--block-consistency" not in "\n".join(postrun)

    def test_report_fields_are_gone(self):
        import numpy as np
        import pandas as pd
        from factor_research.pool import factor_gate_report
        rng = np.random.default_rng(7)
        dates = pd.date_range("2020-01-01", periods=250, freq="B")
        cols = [f"s{i}" for i in range(5)]
        F = pd.DataFrame(rng.normal(0, 1, (250, 5)), index=dates, columns=cols)
        resid = pd.DataFrame(rng.normal(0, 0.01, (250, 5)), index=dates, columns=cols)
        rep = factor_gate_report(F, resid, ls_returns=rng.normal(0, 0.01, 250),
                                 n_trials=2)
        for key in ("block_pos_frac", "worst_block_mdd", "block_consistency_pass",
                    "icir_band_pass", "fit_consistency_pass"):
            assert key not in rep, key


class TestNoDrawdownRequirement:
    """Требования по просадке окна обучения в контуре нет (2026-07-28).

    Прежний потолок 20% был решением, а не постановкой задачи: при нём допуск проходили
    единицы, при 0.40 не отсеивался никто, то есть величина делила прогоны, а не
    кандидатов. Гейт и константа убраны, просадка осталась числом в отчёте.
    """

    def test_gate_function_is_gone(self):
        import factor_research.pool as pool
        assert not hasattr(pool, "mdd_gate")
        assert not hasattr(pool, "ALPHA_MAX_MDD")

    def test_admission_ignores_a_deep_fit_drawdown(self):
        rep = _rep()
        rep["mdd_fit"] = 0.42          # число в отчёте, не условие
        for regime in PRESETS:
            assert gate_regime_admit(rep, gates=regime) is True, regime

    def test_scripts_do_not_set_a_drawdown_ceiling(self):
        root = Path(__file__).resolve().parents[1]
        for name in ("postrun_alpha.sh", "run_alpha.sh"):
            lines = [ln for ln in (root / "scripts" / name).read_text().splitlines()
                     if not ln.lstrip().startswith("#")]
            assert "ALPHA_MAX_MDD" not in "\n".join(lines), name


def test_launcher_refuses_the_walkforward_flags():
    """The launcher must reject --walkforward / --wf-* instead of silently ignoring
    them: old command lines from the logs must fail loudly rather than run with a
    different meaning (geometry fixed at 100/30/30 since 2026-07-28)."""
    root = Path(__file__).resolve().parents[1]
    run_sh = (root / "scripts" / "run_alpha.sh").read_text()
    assert "--walkforward|--wf-lookback|--wf-test)" in run_sh
    assert 'die "ключ $1 отключён' in run_sh


def test_postrun_still_takes_the_geometry_explicitly():
    """postrun_alpha.sh is a documented standalone entry point; its explicit
    geometry arguments keep the offline stages on the same walk-forward windows
    the fitness used, and the resolved geometry is logged."""
    root = Path(__file__).resolve().parents[1]
    postrun_sh = (root / "scripts" / "postrun_alpha.sh").read_text()
    assert '--wf-lookback)   WF_LOOKBACK="${2:-}"' in postrun_sh
    assert '--wf-test)       WF_TEST="${2:-}"' in postrun_sh
    assert 'export ALPHA_WF_LOOKBACK="$WF_LOOKBACK"' in postrun_sh
    assert 'export ALPHA_WF_TEST="$WF_TEST" ALPHA_WF_STEP="$WF_TEST"' in postrun_sh
    # the resolved geometry is logged, so a fitness/gate mismatch is visible
    assert "окна walk-forward" in postrun_sh
