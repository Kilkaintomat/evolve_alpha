"""Metric cards vs tz_metrics, accuracy stats, BH-FDR and portfolio selection."""
from __future__ import annotations

from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from foundation.splits import TEST_START, VAL_END, VAL_START
from foundation.tz_walkforward import tz_metrics
from ts_alpha.config import TSAlphaConfig
from ts_alpha.metrics import accuracy_stats, bh_fdr, slice_mask, stream_metrics
from ts_alpha.portfolio import (assign_direction, mddew_stream, select_book,
                                sleeve_stats)

CFG = TSAlphaConfig()


class TestStreamMetrics:
    def test_matches_tz_metrics_formulas(self):
        rng = np.random.default_rng(5)
        idx = pd.bdate_range("2021-01-01", periods=500)
        pnl = pd.Series(rng.normal(0.0004, 0.012, 500), index=idx)
        mine = stream_metrics(pnl)
        # path metrics: tz normalizes equity by its first element, so give the
        # reference a leading day-zero row (equity 1.0, zero return)
        idx0 = pd.bdate_range(end=idx[0] - pd.Timedelta(days=1), periods=1)
        pnl0 = pd.concat([pd.Series([0.0], index=idx0), pnl])
        equity0 = (1.0 + pnl0).cumprod()
        daily0 = pd.DataFrame({"equity": equity0, "ret": pnl0, "cash_frac": 0.0,
                               "n_held": 1.0, "fee": 0.0})
        ref_path = tz_metrics(daily0, ruonia_daily=None)
        for key in ("calmar", "max_drawdown", "cagr", "net_pnl", "ulcer"):
            assert mine[key] == pytest.approx(ref_path[key], rel=1e-9), key
        # return metrics: computed straight from the pnl series in both
        equity = (1.0 + pnl).cumprod()
        daily = pd.DataFrame({"equity": equity, "ret": pnl, "cash_frac": 0.0,
                              "n_held": 1.0, "fee": 0.0}, index=idx)
        ref_ret = tz_metrics(daily, ruonia_daily=None)
        for key in ("sharpe", "sortino"):
            assert mine[key] == pytest.approx(ref_ret[key], rel=1e-9), key

    def test_risk_ratios_are_raw_not_excess_over_cash(self):
        """Ни Sharpe, ни Sortino не вычитают ставку (решение 2026-07-30).

        Прежняя конвенция вычитала RUONIA, и поток, стоящий в деньгах, получал
        Sharpe около -3 при положительном net_pnl. Тест держит новую формулу:
        оба отношения считаются от самого потока, а sharpe_raw это синоним.
        """
        rng = np.random.default_rng(11)
        idx = pd.bdate_range("2021-01-01", periods=400)
        pnl = pd.Series(rng.normal(0.0006, 0.01, 400), index=idx)
        card = stream_metrics(pnl)

        want_sharpe = pnl.mean() / pnl.std(ddof=0) * np.sqrt(252)
        assert card["sharpe"] == pytest.approx(want_sharpe, rel=1e-9)
        assert card["sharpe_raw"] == pytest.approx(card["sharpe"], rel=1e-12)

        down = pnl[pnl < 0]
        want_sortino = pnl.mean() / down.std(ddof=1) * np.sqrt(252)
        assert card["sortino"] == pytest.approx(want_sortino, rel=1e-9)

    def test_cash_like_stream_keeps_positive_sharpe(self):
        """Поток, зарабатывающий примерно ставку, больше не штрафуется за это."""
        rng = np.random.default_rng(12)
        idx = pd.bdate_range("2021-01-01", periods=300)
        pnl = pd.Series(rng.normal(0.0005, 0.0002, 300), index=idx)
        assert stream_metrics(pnl)["sharpe"] > 0


class TestAccuracy:
    def test_counts_and_pvalues(self):
        idx = pd.bdate_range("2022-01-03", periods=10)
        ret = pd.Series([0, 0, 0.01, -0.01, 0.01, 0.01, -0.01, 0, 0, 0],
                        index=idx, dtype=float)
        s = pd.Series(0.0, index=idx)
        s.iloc[0] = 1.0     # realized ret_{t+2} = +1% -> correct long
        s.iloc[1] = 1.0     # realized -1% -> wrong long
        s.iloc[2] = -1.0    # realized +1% -> wrong short
        out = accuracy_stats(s, ret)
        assert out["n_long"] == 2 and out["n_short"] == 1
        assert out["acc_long"] == pytest.approx(0.5)
        assert out["acc_short"] == pytest.approx(0.0)
        assert out["p50_long"] == pytest.approx(1.0)
        assert out["coverage"] == pytest.approx(0.3)

    def test_bh_fdr_classic(self):
        p = pd.Series({"a": 0.01, "b": 0.02, "c": 0.30, "d": 0.04})
        out = bh_fdr(p, alpha=0.05)
        assert bool(out.loc["a", "reject"]) and bool(out.loc["b", "reject"])
        assert not bool(out.loc["c", "reject"])
        assert not bool(out.loc["d", "reject"])


class TestSliceMask:
    def test_val_and_test_ranges(self):
        idx = pd.DatetimeIndex(["2022-12-30", "2023-01-03", "2024-12-28",
                                "2025-01-06", "2026-05-29"])
        val = slice_mask(idx, "val")
        test = slice_mask(idx, "test")
        assert list(val.values) == [False, True, True, False, False]
        assert list(test.values) == [False, False, False, True, True]
        assert (idx[val.values] >= VAL_START).all()
        assert (idx[val.values] <= VAL_END).all()
        assert (idx[test.values] >= TEST_START).all()


def _quarter_dates(year_q: str) -> pd.DatetimeIndex:
    period = pd.Period(year_q, freq="Q")
    return pd.bdate_range(period.start_time, period.end_time)


class TestPortfolio:
    def _sleeves(self, dates: pd.DatetimeIndex) -> dict:
        rng = np.random.default_rng(9)
        steady = pd.Series(rng.normal(0.0008, 0.002, len(dates)), index=dates)
        noisy_neg = pd.Series(rng.normal(-0.001, 0.01, len(dates)), index=dates)
        shorty = pd.Series(rng.normal(0.0012, 0.002, len(dates)), index=dates)
        zero = pd.Series(0.0, index=dates)
        return {
            "AAA": {"long": steady, "short": zero},
            "BBB": {"long": noisy_neg, "short": shorty},
            "CCC": {"long": zero, "short": zero},      # never trades
        }

    def test_direction_assignment(self):
        dates = pd.bdate_range("2020-01-01", "2020-06-30")
        sleeves = self._sleeves(dates)
        stats = sleeve_stats(sleeves, dates)
        assigned = assign_direction(stats)
        got = dict(zip(assigned["secid"], assigned["side"]))
        assert got["AAA"] == "long"
        assert got["BBB"] == "short"
        assert "CCC" not in got                      # inactive sleeve dropped

    def test_select_book_beta_filter_and_mdd_rank(self):
        assigned = pd.DataFrame([
            {"secid": "AAA", "side": "long", "sharpe": 2.0, "mdd": 0.05},
            {"secid": "DDD", "side": "long", "sharpe": 1.0, "mdd": 0.01},
            {"secid": "EEE", "side": "long", "sharpe": 1.5, "mdd": 0.10},
            {"secid": "BBB", "side": "short", "sharpe": 1.2, "mdd": 0.02},
        ])
        betas = pd.Series({"AAA": 1.5, "DDD": 0.8, "EEE": 0.9, "BBB": 0.5})
        cfg = replace(CFG, top_n_per_side=2)
        book = select_book(assigned, betas, cfg, beta_filter=True)
        assert book["long"] == ["DDD", "EEE"]        # AAA dropped by beta > 1
        assert book["short"] == ["BBB"]
        book_nf = select_book(assigned, betas, cfg, beta_filter=False)
        assert book_nf["long"] == ["DDD", "AAA"]     # mdd ascending

    def test_mddew_stream_equal_weight_and_quarter_scope(self):
        dates = pd.bdate_range("2020-01-01", "2020-12-31")
        sleeves = self._sleeves(dates)
        sel = pd.DataFrame([
            {"quarter": "2020Q3", "side": "long", "secid": "AAA"},
            {"quarter": "2020Q3", "side": "short", "secid": "BBB"},
        ])
        streams = mddew_stream(sleeves, sel, dates)
        q3 = dates.to_period("Q").astype(str) == "2020Q3"
        expected = 0.5 * (sleeves["AAA"]["long"][q3] + sleeves["BBB"]["short"][q3])
        assert np.allclose(streams.loc[q3, "combined"].values, expected.values)
        assert (streams.loc[~q3, "combined"] == 0).all()
        assert (streams.loc[q3, "long"].values ==
                pytest.approx((0.5 * sleeves["AAA"]["long"][q3]).values))
