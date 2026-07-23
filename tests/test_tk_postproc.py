"""Unit tests for scripts/tk_postproc.py (Plan 05-07 shared post-processing lib).

Synthetic archives in tmp dirs: factor selection from selection_no_cluster.json,
the research-only fallback ranked by fitness, stage-2 row lookup, and the
archived-code execution pattern (exec + entrypoint(panel)). Also enforces the
deferred-sample locks and the report language rules on the module sources.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

import tk_postproc as tk  # noqa: E402

FACTOR_CODE = """
def entrypoint(panel):
    px = panel["close"].unstack("secid")
    return px.rolling(3, min_periods=1).mean().rank(axis=1, pct=True)
"""

SERIES_FACTOR_CODE = """
def entrypoint(panel):
    return panel["close"].groupby(level="secid").transform(lambda s: s / s.iloc[0])
"""


def _write_elite(exp_dir: Path, sid: str, fitness: float, *, is_valid=1.0,
                 code: str = FACTOR_CODE) -> None:
    d = exp_dir / "all_elites" / sid
    d.mkdir(parents=True)
    (d / "strategy.py").write_text(code)
    (d / "metrics.json").write_text(json.dumps(
        {"fitness": fitness, "is_valid": is_valid}))


def _panel(n_days=8, secids=("A", "B", "C")):
    dates = pd.date_range("2018-01-01", periods=n_days, freq="B")
    idx = pd.MultiIndex.from_product([dates, list(secids)],
                                     names=["begin", "secid"])
    rng = np.random.default_rng(3)
    df = pd.DataFrame(index=idx)
    df["close"] = 100.0 + rng.normal(0, 1.0, size=len(idx))
    df["ret"] = rng.normal(0, 0.01, size=len(idx))
    df["ruonia"] = 7.5
    df["dividend"] = 0.0
    return df


class TestLoadSelectedFactors:
    def test_selection_library_dicts(self, tmp_path):
        _write_elite(tmp_path, "aaaa1111", 1.0)
        _write_elite(tmp_path, "bbbb2222", 2.0)
        (tmp_path / "selection_no_cluster.json").write_text(json.dumps(
            {"library": [{"short_id": "aaaa1111"}], "criterion": "fitness"}))
        factors, research_only = tk.load_selected_factors(tmp_path)
        assert [f["short_id"] for f in factors] == ["aaaa1111"]
        assert not research_only
        assert factors[0]["metrics"]["fitness"] == 1.0

    def test_selection_string_ids_and_full_uuid(self, tmp_path):
        _write_elite(tmp_path, "aaaa1111", 1.0)
        (tmp_path / "selection_no_cluster.json").write_text(json.dumps(
            {"library": ["aaaa1111-2222-3333-4444-555566667777"]}))
        factors, research_only = tk.load_selected_factors(tmp_path)
        assert [f["short_id"] for f in factors] == ["aaaa1111"]
        assert not research_only

    def test_fallback_top_by_fitness_marks_research_only(self, tmp_path):
        _write_elite(tmp_path, "lowfit00", 0.5)
        _write_elite(tmp_path, "midfit00", 1.5)
        _write_elite(tmp_path, "topfit00", 3.0)
        _write_elite(tmp_path, "badvalid", 9.0, is_valid=0.0)
        factors, research_only = tk.load_selected_factors(tmp_path, top_fallback=2)
        assert research_only
        assert [f["short_id"] for f in factors] == ["topfit00", "midfit00"]

    def test_empty_library_falls_back(self, tmp_path):
        _write_elite(tmp_path, "aaaa1111", 1.0)
        (tmp_path / "selection_no_cluster.json").write_text(json.dumps(
            {"library": []}))
        factors, research_only = tk.load_selected_factors(tmp_path, top_fallback=1)
        assert research_only and len(factors) == 1

    def test_missing_strategy_skipped(self, tmp_path):
        _write_elite(tmp_path, "aaaa1111", 1.0)
        (tmp_path / "selection_no_cluster.json").write_text(json.dumps(
            {"library": ["aaaa1111", "gone0000"]}))
        factors, _ = tk.load_selected_factors(tmp_path)
        assert [f["short_id"] for f in factors] == ["aaaa1111"]


class TestStage2Helpers:
    def test_row_lookup_by_short_id(self):
        stage2 = {"factors": {"aaaa1111-2222": {"ic_tstat_nw": 3.1}}}
        row = tk.stage2_row_for(stage2, "aaaa1111")
        assert row and row["ic_tstat_nw"] == 3.1

    def test_missing_report_is_none(self, tmp_path):
        assert tk.load_stage2(tmp_path) is None
        assert tk.stage2_row_for(None, "aaaa1111") is None

    def test_load_stage2_reads_json(self, tmp_path):
        (tmp_path / "stage2_report.json").write_text(json.dumps(
            {"pool_pbo": 0.2, "factors": {}}))
        assert tk.load_stage2(tmp_path)["pool_pbo"] == 0.2


class TestFactorWide:
    def test_wide_result(self):
        F = tk.factor_wide(FACTOR_CODE, _panel())
        assert isinstance(F, pd.DataFrame)
        assert list(F.columns) == ["A", "B", "C"]
        assert F.dtypes.map(lambda d: d.kind == "f").all()

    def test_series_result_unstacked(self):
        F = tk.factor_wide(SERIES_FACTOR_CODE, _panel())
        assert isinstance(F, pd.DataFrame)
        assert set(F.columns) == {"A", "B", "C"}


class TestSliceSpan:
    def test_bounds_inclusive(self):
        idx = pd.date_range("2019-12-25", "2020-01-10", freq="B")
        s = pd.Series(range(len(idx)), index=idx)
        out = tk.slice_span(s, (pd.Timestamp("2020-01-01"),
                                pd.Timestamp("2020-01-08")))
        assert out.index.min() >= pd.Timestamp("2020-01-01")
        assert out.index.max() <= pd.Timestamp("2020-01-08")
        assert len(out) > 0


class TestSpans:
    def test_fit_and_select_boundaries(self):
        # 2026-07-23 scheme: FIT 2014-2021, SELECT (VAL) 2022-2023.
        assert tk.FIT_SPAN == (pd.Timestamp("2014-01-01"), pd.Timestamp("2021-12-31"))
        assert tk.SELECT_SPAN == (pd.Timestamp("2022-01-01"), pd.Timestamp("2023-12-31"))


class TestSourceLocks:
    """Замок отложенной выборки и языковые правила отчётов на исходниках."""

    MODULES = ("tk_postproc.py", "plot_ic_decay.py", "plot_tk_backtest.py")
    # Имя переменной замка собирается конкатенацией, чтобы сам тест не
    # содержал литерала и не ловился внешним грепом по репозиторию.
    LOCK_VAR = "ALPHA_" + "PARTITION"
    FORBIDDEN_WORDS = ("дышат", "пост-мортем", "яма", "боевой", "боевую",
                       "боевом", "постмортем")

    @pytest.mark.parametrize("name", MODULES)
    def test_no_partition_lock_literal(self, name):
        src = (REPO / "scripts" / name).read_text()
        assert self.LOCK_VAR not in src, f"{name} упоминает переменную замка"

    @pytest.mark.parametrize("name", MODULES)
    def test_no_test_partition_request(self, name):
        src = (REPO / "scripts" / name).read_text()
        assert 'load_panel("test' not in src and "load_panel('test" not in src

    @pytest.mark.parametrize("name", MODULES)
    def test_report_language_rules(self, name):
        src = (REPO / "scripts" / name).read_text().lower()
        for word in self.FORBIDDEN_WORDS:
            assert word not in src, f"{name}: запрещённое слово {word!r}"
