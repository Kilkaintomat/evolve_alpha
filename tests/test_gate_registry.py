"""Реестр проверок стадии 2: порог как функция числа блоков, ограничители применимости,
роли gate/diagnostic по пресету и геометрии, эффективный порог, и проверка того, что
множество проверок с ролью gate совпадает с полями, которые реально участвуют в
pool.gate_regime_admit."""
from __future__ import annotations

import math
from itertools import product

import numpy as np
import pytest

from factor_research import gate_registry as gr
from factor_research.pool import gate_regime_admit


class TestSignThreshold:
    @pytest.mark.parametrize("k,alpha,s", [(5, 0.30, 5), (9, 0.30, 7), (12, 0.30, 9),
                                           (20, 0.30, 13), (9, 0.25, 7), (11, 0.30, 8)])
    def test_threshold_moves_with_k(self, k, alpha, s):
        got, p = gr.sign_threshold(k, alpha)
        assert got == s
        assert p <= alpha
        assert gr.two_sided_sign_tail(k, s - 1) > alpha        # минимальность

    def test_nine_blocks_default_alpha_gives_seven_of_nine(self):
        """Якорь знака выбирается по тем же блокам, поэтому хвост двусторонний.

        Прежние «6 из 9» объявлялись уровнем 0.254 (односторонний хвост), а на чистом шуме
        пропускали около 0.48 — см. tests/test_cutout_calibration.py.
        """
        s, p = gr.sign_threshold(9, gr.HOLE_SIGN_ALPHA)
        assert s == 7 and math.isclose(p, 2 * 46 / 512)
        assert math.isclose(gr.two_sided_sign_tail(9, 6), 2 * 130 / 512)   # прежний порог

    def test_unattainable_threshold(self):
        s, p = gr.sign_threshold(1, 0.30)
        assert s is None and math.isnan(p)
        s0, p0 = gr.sign_threshold(0, 0.30)
        assert s0 is None and math.isnan(p0)
        # при K=2 даже «оба блока со знаком якоря» стоит 0.5 под нулём
        s2, p2 = gr.sign_threshold(2, 0.30)
        assert s2 is None and math.isnan(p2)

    def test_binom_tail(self):
        assert math.isclose(gr.binom_tail(9, 6), 130 / 512)
        assert gr.binom_tail(9, 0) == 1.0
        assert gr.binom_tail(9, 10) == 0.0

    def test_two_sided_tail_caps_at_one(self):
        assert gr.two_sided_sign_tail(9, 0) == 1.0
        assert gr.two_sided_sign_tail(9, 4) == 1.0
        assert math.isclose(gr.two_sided_sign_tail(9, 9), 2 / 512)


class TestApplicability:
    def test_hac_needs_ten_bars_per_block(self):
        ok, why = gr.check_applicable("ic_tstat_nw", n_blocks=9, min_block_bars=9)
        assert ok is False and "10" in why
        assert gr.check_applicable("ic_tstat_nw", n_blocks=1, min_block_bars=10)[0] is True

    def test_sign_needs_two_blocks_and_attainable_threshold(self):
        assert gr.check_applicable("hole_sign", n_blocks=1, min_block_bars=50)[0] is False
        assert gr.check_applicable("hole_sign", n_blocks=3, min_block_bars=50)[0] is True
        # двусторонний уровень: при K=2 «оба со знаком якоря» стоит 0.5, порог недостижим
        assert gr.check_applicable("hole_sign", n_blocks=2, min_block_bars=50)[0] is False
        assert gr.check_applicable("hole_sign", n_blocks=2, min_block_bars=50,
                                   alpha=0.51)[0] is True
        assert gr.check_applicable("hole_sign", n_blocks=3, min_block_bars=50,
                                   alpha=0.1)[0] is False

    @pytest.mark.parametrize("cid,k_bad,k_ok", [("hole_bootstrap", 4, 5),
                                                ("leave_one_hole_out", 2, 3),
                                                ("pbo_cscv", 3, 4)])
    def test_block_count_floors(self, cid, k_bad, k_ok):
        assert gr.check_applicable(cid, n_blocks=k_bad, min_block_bars=50)[0] is False
        assert gr.check_applicable(cid, n_blocks=k_ok, min_block_bars=50)[0] is True

    def test_pbo_needs_ten_bars_per_block(self):
        assert gr.check_applicable("pbo_cscv", n_blocks=8, min_block_bars=5)[0] is False

    def test_unknown_check(self):
        with pytest.raises(KeyError):
            gr.check_applicable("no_such", n_blocks=9, min_block_bars=50)


class TestRoles:
    def test_autocorr_is_a_gate_only_under_strong(self):
        for preset in gr.PRESETS:
            role = gr.role_of("autocorr", preset, cutout=False)
            assert role == ("gate" if preset == "strong" else "diagnostic"), preset

    def test_rolling_window_leaves_the_conjunction_on_a_cutout(self):
        assert gr.role_of("ic_stability_roll63", "strong", cutout=False) == "gate"
        assert gr.role_of("ic_stability_roll63", "strong", cutout=True) == "diagnostic"
        assert gr.role_of("hole_sign", "strong", cutout=True) == "gate"
        assert gr.role_of("hole_sign", "strong", cutout=False) == "absent"

    def test_effective_tstat_under_strong_is_hlz(self):
        params = {"tstat_gate": 2.0, "hlz_tstat": 3.0}
        assert gr.effective_tstat(params, "strong") == 3.0
        assert gr.effective_tstat(params, "ensemble") == 2.0
        assert gr.effective_tstat({"tstat_gate": 3.5, "hlz_tstat": 3.0}, "strong") == 3.5

    def test_diagnostic_ids_keep_the_legacy_list_outside_strong(self):
        assert gr.diagnostic_ids("ensemble", cutout=False) == \
            ["deflated_sharpe", "rank_autocorr", "adf"]
        assert gr.diagnostic_ids("ensemble", cutout=True) == \
            ["deflated_sharpe", "rank_autocorr", "adf", "ic_stability_roll63"]
        assert gr.diagnostic_ids("strong", cutout=False) == ["deflated_sharpe", "adf"]

    def test_roles_table_marks_inapplicable_gates(self):
        rows = gr.roles_table("strong", True, {"tstat_gate": 2.0, "hlz_tstat": 3.0,
                                                "hole_sign_alpha": 0.30},
                              n_blocks=4, min_block_bars=50)
        by_id = {r["id"]: r for r in rows}
        assert by_id["hole_sign"]["role"] == "gate" and by_id["hole_sign"]["applicable"] is True
        assert by_id["hole_bootstrap"]["applicable"] is False     # нужно K >= 5
        assert by_id["ic_tstat_nw"]["threshold"].startswith("|t_NW| >= 3")
        assert "4 of 4" in by_id["hole_sign"]["threshold"]
        assert "hole_sign" not in {r["id"] for r in gr.roles_table("strong", False, {})}

    def test_override_reports_the_geometry_the_check_actually_ran_on(self):
        """CSCV считается на матрице рядов IC, а не на объявленных дырах.

        Без override отчёт печатал pbo_cscv applicable=true рядом с pool_pbo=nan.
        """
        params = {"tstat_gate": 2.0, "hlz_tstat": 3.0, "hole_sign_alpha": 0.30}
        rows = gr.roles_table("strong", True, params, n_blocks=9, min_block_bars=47,
                              override={"pbo_cscv": (6, 6)})
        by_id = {r["id"]: r for r in rows}
        assert by_id["pbo_cscv"]["applicable"] is False and "6" in by_id["pbo_cscv"]["reason"]
        assert by_id["hole_sign"]["applicable"] is True
        assert by_id["ic_tstat_nw"]["applicable"] is True

    def test_funnel_order(self):
        flat = gr.funnel_stages(cutout=False)
        cut = gr.funnel_stages(cutout=True)
        assert flat[:5] == ["candidates", "evaluated", "leak_ok", "ic_tstat_pass", "fdr_pass"]
        assert "stability_pass" in flat and "hole_sign_pass" not in flat
        assert "hole_sign_pass" in cut and "stability_pass" not in cut
        assert flat[-1] == "hard_admitted" and cut[-1] == "hard_admitted"

    def test_unknown_preset(self):
        with pytest.raises(ValueError):
            gr.candidate_gate_fields("no_such", False)


ALL_FIELDS = ["leak_ok", "ic_tstat_pass", "stability_pass", "hole_sign_pass",
              "stability_full_pass", "hlz_pass", "autocorr_pass", "sign_agreement_pass",
              "dsr_pass", "adf_pass", "style_proxy", "fdr_pass", "pool_pbo_pass"]


def _legacy_admit(rep: dict, *, gates: str, cutout: bool) -> bool:
    """Конъюнкция до реестра (pool.gate_regime_admit на 09.09.2026), для сверки.

    Тогда базовая батарея приходила составным полем admissible =
    ic_tstat_pass ∧ stability_pass (плоско) либо ic_tstat_pass ∧ hole_sign_pass (вырез).
    """
    base = bool(rep.get("ic_tstat_pass", False)) and bool(
        rep.get("hole_sign_pass", False) if cutout else rep.get("stability_pass", False))
    admissible = (base and bool(rep.get("leak_ok", False))
                  and bool(rep.get("stability_full_pass", False)))
    if cutout:
        admissible = admissible and bool(rep.get("hole_sign_pass", False))
    if gates == "strong":
        admissible = (admissible and bool(rep.get("hlz_pass", False))
                      and bool(rep.get("autocorr_pass", False))
                      and bool(rep.get("sign_agreement_pass", False)))
    return admissible


class TestConjunctionMatchesRegistry:
    def test_gate_fields_are_exactly_the_fields_that_flip_admission(self):
        for preset, cutout in product(gr.PRESETS, (False, True)):
            gates = set(gr.candidate_gate_fields(preset, cutout))
            full = {f: True for f in ALL_FIELDS}
            assert gate_regime_admit(full, gates=preset, cutout=cutout) is True
            for f in ALL_FIELDS:
                broken = {**full, f: False}
                flips = gate_regime_admit(broken, gates=preset, cutout=cutout) is False
                assert flips == (f in gates), (preset, cutout, f)

    def test_registry_reproduces_the_legacy_conjunction(self):
        rng = np.random.default_rng(5)
        for preset, cutout in product(gr.PRESETS, (False, True)):
            for _ in range(200):
                rep = {f: bool(rng.integers(0, 2)) for f in ALL_FIELDS}
                assert gate_regime_admit(rep, gates=preset, cutout=cutout) == \
                    _legacy_admit(rep, gates=preset, cutout=cutout), (preset, cutout, rep)

    def test_missing_fields_fail_closed(self):
        assert gate_regime_admit({}, gates="ensemble") is False
        assert gate_regime_admit({}, gates="strong", cutout=True) is False

    def test_pool_level_gates_are_declared(self):
        assert gr.pool_gate_fields("paper_strict", False) == ["pool_pbo_pass"]
        assert gr.pool_gate_fields("strong", True) == ["fdr_pass"]
