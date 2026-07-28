"""ALPHA_STAGE2_BOOK switch (stat-tests audit 2026-07-17, action items 1-2, 4).

The stage-2 V1 book layer historically came from the tz walk-forward simulator
(RUONIA cash parking; its top_k is fixed at 10 since 2026-07-28). The exp_15/16 contour trades the
top-k/drop-1 book of factor_portfolio.topk_sim, so DSR/PBO/correlation series
should be buildable on that book. The switch is additive: default "tz" keeps the
existing behaviour untouched; "topk" swaps only the book construction.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]


def _panel(dates, secids, ret, close=100.0, dividend=None, ruonia=0.0):
    idx = pd.MultiIndex.from_product([dates, secids], names=["begin", "secid"])
    df = pd.DataFrame(index=idx)
    df["ret"] = np.asarray(ret, dtype=float).reshape(len(dates) * len(secids))
    df["close"] = close
    df["dividend"] = 0.0 if dividend is None else np.asarray(dividend, dtype=float).reshape(-1)
    df["ruonia"] = ruonia
    return df


class TestStage2BookEnv:
    def test_default_is_tz(self, monkeypatch):
        from factor_portfolio.stage2_book import stage2_book
        monkeypatch.delenv("ALPHA_STAGE2_BOOK", raising=False)
        assert stage2_book() == "tz"

    def test_env_topk(self, monkeypatch):
        from factor_portfolio.stage2_book import stage2_book
        monkeypatch.setenv("ALPHA_STAGE2_BOOK", "topk")
        assert stage2_book() == "topk"

    def test_unknown_value_raises(self, monkeypatch):
        from factor_portfolio.stage2_book import stage2_book
        monkeypatch.setenv("ALPHA_STAGE2_BOOK", "bogus")
        with pytest.raises(ValueError):
            stage2_book()

    def test_read_at_call_time_not_import_time(self, monkeypatch):
        # foundation-style import-time env constants are a known gotcha; the
        # switch must react to the env of the CALL, not of the import.
        from factor_portfolio.stage2_book import stage2_book
        monkeypatch.delenv("ALPHA_STAGE2_BOOK", raising=False)
        assert stage2_book() == "tz"
        monkeypatch.setenv("ALPHA_STAGE2_BOOK", "topk")
        assert stage2_book() == "topk"


class TestTopkV1Book:
    def setup_method(self):
        rng = np.random.default_rng(42)
        self.dates = pd.date_range("2019-01-01", periods=260, freq="B")
        self.secids = [f"S{i:02d}" for i in range(12)]
        ret = rng.normal(0.0003, 0.02, size=(260, 12))
        self.panel = _panel(self.dates, self.secids, ret, ruonia=7.5)
        self.factor = pd.DataFrame(rng.normal(size=(260, 12)),
                                   index=self.dates, columns=self.secids)
        self.start, self.stop = self.dates[60], self.dates[199]

    def test_daily_frame_contract(self):
        from factor_portfolio.stage2_book import topk_v1_book
        res = topk_v1_book(self.factor, self.panel,
                           sim_start=self.start, sim_stop=self.stop)
        assert {"ret", "cash_frac"} <= set(res.daily.columns)
        # documented full-investment assumption (audit item 2): cash_frac = 0
        assert (res.daily["cash_frac"] == 0.0).all()
        assert res.daily.index[0] == self.start
        assert res.daily.index[-1] == self.stop
        for key in ("sharpe", "calmar", "sortino", "max_drawdown", "net_pnl",
                    "martin", "ulcer"):
            assert key in res.metrics, key
        assert "net" not in res.metrics and "equity" not in res.metrics

    def test_prefix_causality_vs_full_sim(self):
        # Truncating the panel at sim_stop must not change any bar before it
        # (the sim is forward-only); this pins audit item 4: the window handling
        # adds no second lag and no look-back distortion.
        from factor_portfolio.stage2_book import topk_v1_book
        from factor_portfolio.topk_sim import simulate_topk_dropout
        full = simulate_topk_dropout(self.factor, self.panel, k=10, n_drop=1,
                                     fee=3e-4, sim_start=self.start)
        res = topk_v1_book(self.factor, self.panel,
                           sim_start=self.start, sim_stop=self.stop)
        expected = full["net"].loc[:self.stop]
        assert len(expected) == len(res.daily)
        assert np.allclose(res.daily["ret"].to_numpy(), expected.to_numpy(),
                           rtol=0.0, atol=0.0)

    def test_metrics_match_truncated_window(self):
        from factor_portfolio.stage2_book import topk_v1_book
        from factor_portfolio.topk_sim import simulate_topk_dropout
        keep = self.panel.index.get_level_values("begin") <= self.stop
        card = simulate_topk_dropout(self.factor, self.panel.loc[keep],
                                     k=10, n_drop=1, fee=3e-4, sim_start=self.start)
        res = topk_v1_book(self.factor, self.panel,
                           sim_start=self.start, sim_stop=self.stop)
        for key in ("net_pnl", "calmar", "sharpe", "max_drawdown", "ulcer", "martin"):
            assert res.metrics[key] == pytest.approx(card[key], rel=0, abs=0), key

    def test_selection_series_full_investment(self):
        # With cash_frac=0 the long-book comparison series is exactly ret - mkt
        # (audit item 8: the pointwise identity at full investment).
        from factor_portfolio.stage2_book import topk_v1_book
        from foundation.tz_walkforward import selection_series
        res = topk_v1_book(self.factor, self.panel,
                           sim_start=self.start, sim_stop=self.stop)
        rng = np.random.default_rng(7)
        mkt = pd.Series(rng.normal(0.0, 0.01, len(res.daily)), index=res.daily.index)
        sel = selection_series(res.daily, mkt, "long")
        assert np.allclose(sel.to_numpy(),
                           (res.daily["ret"] - mkt).to_numpy(), rtol=0.0, atol=0.0)

    def test_contour_params_from_env(self, monkeypatch):
        # defaults k=10/n_drop=1/fee=3bp follow the live tk contour envs
        from factor_portfolio.stage2_book import topk_v1_book
        monkeypatch.setenv("ALPHA_TK_TOPK", "5")
        res = topk_v1_book(self.factor, self.panel,
                           sim_start=self.start, sim_stop=self.stop)
        assert res.metrics["mean_n_held"] <= 5.0


def test_run_stage2_default_tz_path_preserved():
    """T-05-15 style guard: the tz book construction line stays verbatim in the
    default branch of run_stage2.py; the switch only adds an opt-in branch."""
    src = (ROOT / "scripts" / "run_stage2.py").read_text()
    assert "run_walkforward(val_panel, F_val, sim_start=GATE_START, sim_stop=GATE_END)" in src
    assert "stage2_book" in src


def _equity(values, start="2022-01-03"):
    idx = pd.date_range(start, periods=len(values), freq="B")
    return pd.Series(np.asarray(values, dtype=float), index=idx, name="equity")


class TestEquityBlocks:
    """Per-test-window split: the geometry the stability gate judges."""

    def test_window_count_and_bounds(self):
        from factor_portfolio.stage2_book import equity_blocks
        eq = _equity(np.linspace(1.0, 2.0, 100))
        blocks = equity_blocks(eq, minitest=30, step=30)
        # 100 bars at 30 per window: three full windows and a trailing 10-bar one
        assert len(blocks) == 4
        assert [b["end"] - b["start"] for b in blocks][:3] == [
            eq.index[29] - eq.index[0]] * 3
        assert blocks[-1]["start"] == eq.index[90]
        assert blocks[-1]["end"] == eq.index[99]

    def test_each_window_rebased_at_its_own_first_bar(self):
        from factor_portfolio.stage2_book import equity_blocks
        # Doubling every window: net_pnl per window is +100%, not the +700% of
        # the stitched curve. This is the whole point of the per-window view.
        eq = _equity([1, 2, 2, 4, 4, 8])
        blocks = equity_blocks(eq, minitest=2, step=2)
        assert [round(b["net_pnl"], 10) for b in blocks] == [1.0, 1.0, 1.0]

    def test_drawdown_is_measured_inside_the_window(self):
        from factor_portfolio.stage2_book import equity_blocks
        eq = _equity([1.0, 0.5, 1.0, 1.0])          # 50% drop inside window 1
        blocks = equity_blocks(eq, minitest=2, step=2)
        assert blocks[0]["mdd"] == pytest.approx(0.5)
        assert blocks[1]["mdd"] == pytest.approx(0.0)

    def test_drop_between_windows_is_invisible_to_both(self):
        # Each window is rebased at its own first bar, so a fall that happens
        # across a window boundary belongs to neither. The stitched-curve mdd
        # still catches it; that is the tz metric, reported separately.
        from factor_portfolio.stage2_book import equity_blocks
        blocks = equity_blocks(_equity([1.0, 1.0, 0.5, 1.0]), minitest=2, step=2)
        assert [b["mdd"] for b in blocks] == [0.0, 0.0]

    def test_span_shorter_than_one_window_is_one_partial_block(self):
        from factor_portfolio.stage2_book import equity_blocks
        blocks = equity_blocks(_equity([1.0, 1.1]), minitest=30, step=30)
        assert len(blocks) == 1
        assert blocks[0]["net_pnl"] == pytest.approx(0.1)

    def test_empty_equity_yields_no_blocks(self):
        from factor_portfolio.stage2_book import equity_blocks
        assert equity_blocks(_equity([]), minitest=30, step=30) == []

    def test_non_positive_base_window_is_skipped(self):
        from factor_portfolio.stage2_book import equity_blocks
        eq = _equity([0.0, 1.0, 1.0, 1.2])
        blocks = equity_blocks(eq, minitest=2, step=2)
        assert len(blocks) == 1                      # the 0.0-based window is dropped
        assert blocks[0]["net_pnl"] == pytest.approx(0.2)

    def test_rejects_non_positive_geometry(self):
        from factor_portfolio.stage2_book import equity_blocks
        with pytest.raises(ValueError):
            equity_blocks(_equity([1.0, 1.0]), minitest=0, step=30)
        with pytest.raises(ValueError):
            equity_blocks(_equity([1.0, 1.0]), minitest=30, step=0)


class TestBlockMetrics:
    def test_aggregates(self):
        from factor_portfolio.stage2_book import block_metrics
        m = block_metrics([{"net_pnl": 0.1, "mdd": 0.02},
                           {"net_pnl": -0.1, "mdd": 0.30},
                           {"net_pnl": 0.05, "mdd": 0.10}])
        assert m["block_pos_frac"] == pytest.approx(2 / 3)
        assert m["worst_block_mdd"] == pytest.approx(0.30)

    def test_empty_fallback_is_a_rejection(self):
        from factor_research.pool import block_consistency_gate
        from factor_portfolio.stage2_book import block_metrics
        m = block_metrics([])
        assert m == {"block_pos_frac": 0.0, "worst_block_mdd": 0.0}
        # 0.0 < ALPHA_BLOCK_POS_MIN, so an unsplittable span fails the gate
        assert block_consistency_gate(m) is False

    def test_matches_tz_definition_on_the_same_blocks(self):
        # The two books must mean the same thing by these two names. tz computes
        # them at tz_walkforward.py:227-229 from its own block dicts; feeding the
        # same dicts through block_metrics must reproduce them exactly.
        from factor_portfolio.stage2_book import block_metrics
        blocks = [{"net_pnl": 0.4, "mdd": 0.11}, {"net_pnl": -0.2, "mdd": 0.44},
                  {"net_pnl": 0.0, "mdd": 0.05}]
        tz_pos = float(np.mean([b["net_pnl"] > 0 for b in blocks]))
        tz_worst = float(max(b["mdd"] for b in blocks))
        m = block_metrics(blocks)
        assert m["block_pos_frac"] == tz_pos
        assert m["worst_block_mdd"] == tz_worst


class TestTopkBookReportsBlocks:
    def setup_method(self):
        rng = np.random.default_rng(11)
        self.dates = pd.date_range("2019-01-01", periods=260, freq="B")
        self.secids = [f"S{i:02d}" for i in range(12)]
        self.panel = _panel(self.dates, self.secids,
                            rng.normal(0.0003, 0.02, size=(260, 12)), ruonia=7.5)
        self.factor = pd.DataFrame(rng.normal(size=(260, 12)),
                                   index=self.dates, columns=self.secids)
        self.start, self.stop = self.dates[60], self.dates[199]

    def test_blocks_and_aggregates_are_reported(self, monkeypatch):
        import foundation.tz_walkforward as tzwf
        from factor_portfolio.stage2_book import block_metrics, topk_v1_book
        monkeypatch.setattr(tzwf, "MINITEST", 30, raising=True)
        monkeypatch.setattr(tzwf, "STEP", 30, raising=True)
        res = topk_v1_book(self.factor, self.panel,
                           sim_start=self.start, sim_stop=self.stop)
        assert len(res.daily) == 140                 # 140 bars at 30 per window
        assert len(res.blocks) == 5                  # 4 full + a 20-bar trailing one
        assert res.metrics["block_pos_frac"] == pytest.approx(
            block_metrics(res.blocks)["block_pos_frac"])
        assert res.metrics["worst_block_mdd"] == pytest.approx(
            block_metrics(res.blocks)["worst_block_mdd"])

    def test_window_length_follows_alpha_wf_test(self, monkeypatch):
        import foundation.tz_walkforward as tzwf
        from factor_portfolio.stage2_book import topk_v1_book
        monkeypatch.setattr(tzwf, "MINITEST", 60, raising=True)
        monkeypatch.setattr(tzwf, "STEP", 60, raising=True)
        res = topk_v1_book(self.factor, self.panel,
                           sim_start=self.start, sim_stop=self.stop)
        assert len(res.blocks) == 3                  # 140 bars at 60 per window
        assert res.blocks[0]["start"] == self.start

    def test_book_declares_the_capability(self):
        from factor_portfolio.stage2_book import book_emits_block_metrics
        assert book_emits_block_metrics("topk") is True
        assert book_emits_block_metrics("tz") is True
        assert book_emits_block_metrics("some_future_layer") is False
