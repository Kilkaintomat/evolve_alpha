"""Tests for the exp_11 contour: tail-concentrated signal weights + ricir fitness."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from factor_portfolio.tz_sim import TZParams, target_weights_signal
from alpha_factors.validate import _recency_icir, _signal_weights_wide


def _scores(n: int) -> np.ndarray:
    return np.arange(n, dtype=float)


class TestTailSignalWeights:
    def test_full_tail_is_legacy(self):
        p = TZParams(side="long_short", weight_scheme="signal", signal_tail=1.0)
        w = target_weights_signal(_scores(20), np.ones(20, bool), p)
        assert w.sum() == pytest.approx(0.0, abs=1e-12)          # dollar-neutral
        assert np.abs(w).sum() == pytest.approx(1.0, rel=1e-9)   # fully invested
        assert (w != 0).sum() == 20                              # everyone weighted

    def test_tail_zeroes_the_middle(self):
        p = TZParams(side="long_short", weight_scheme="signal", signal_tail=0.2)
        w = target_weights_signal(_scores(20), np.ones(20, bool), p)
        assert (w != 0).sum() == 8                               # 4 long + 4 short
        assert (w[-4:] > 0).all() and (w[:4] < 0).all()          # tails on the right sides
        assert w[4:16].sum() == 0.0
        assert w.sum() == pytest.approx(0.0, abs=1e-12)
        assert np.abs(w).sum() == pytest.approx(1.0, rel=1e-9)

    def test_tail_respects_cap(self):
        p = TZParams(side="long_short", weight_scheme="signal", signal_tail=0.1,
                     per_name_cap=0.20)
        w = target_weights_signal(_scores(20), np.ones(20, bool), p)
        assert np.abs(w).max() <= 0.20 + 1e-12

    def test_tiny_tail_returns_flat(self):
        p = TZParams(side="long_short", weight_scheme="signal", signal_tail=0.05)
        w = target_weights_signal(_scores(20), np.ones(20, bool), p)   # 2 names < 4 kept
        assert (w == 0).all()

    def test_wide_twin_matches_sim(self):
        """The vectorized fitness twin must reproduce the per-bar sim weights."""
        rng = np.random.default_rng(0)
        dates = pd.bdate_range("2024-01-01", periods=6)
        cols = [f"S{i}" for i in range(15)]
        f = pd.DataFrame(rng.normal(size=(6, 15)), index=dates, columns=cols)
        listed = pd.DataFrame(True, index=dates, columns=cols)
        for tail in (1.0, 0.2):
            wide = _signal_weights_wide(f, listed, tail)
            p = TZParams(side="long_short", weight_scheme="signal", signal_tail=tail,
                         per_name_cap=1.0)   # cap off: the twin is pre-cap
            for t in range(6):
                w_sim = target_weights_signal(f.iloc[t].values, np.ones(15, bool), p)
                assert np.allclose(wide.iloc[t].values, w_sim, atol=1e-12)


class TestRecencyICIR:
    def test_prefers_recent_skill(self):
        n = 1000
        early = pd.Series(np.r_[np.full(n // 2, 0.05), np.zeros(n // 2)]
                          + np.linspace(0, 0, n))
        late = pd.Series(np.r_[np.zeros(n // 2), np.full(n // 2, 0.05)])
        noise = pd.Series(np.random.default_rng(1).normal(0, 0.02, n))
        assert _recency_icir(late + noise, 252) > _recency_icir(early + noise, 252)

    def test_uniform_limit_matches_plain_icir(self):
        rng = np.random.default_rng(2)
        ics = pd.Series(rng.normal(0.02, 0.05, 500))
        plain = float(ics.mean() / ics.std(ddof=0) * np.sqrt(252))
        assert _recency_icir(ics, halflife=1e9) == pytest.approx(plain, rel=1e-6)

    def test_short_series_sentinel(self):
        assert _recency_icir(pd.Series(np.full(10, 0.02)), 252) == -10.0


class TestFitnessComposition:
    def test_turnover_penalty_monotone(self, monkeypatch):
        """Same IC skill, faster factor -> lower ricir fitness."""
        import alpha_factors.validate as v
        monkeypatch.setattr(v, "FITNESS_METRIC", "ricir")
        monkeypatch.setattr(v, "TURNOVER_PENALTY", 0.01)
        rng = np.random.default_rng(3)
        dates = pd.bdate_range("2018-01-01", periods=400)
        cols = [f"S{i}" for i in range(20)]
        idx = pd.MultiIndex.from_product([dates, cols], names=["begin", "secid"])
        base = rng.normal(size=(400, 20)).cumsum(axis=0)         # random-walk prices
        panel = pd.DataFrame({
            "close": np.exp(base / 50).ravel() * 100,
            "ret": rng.normal(0, 0.01, (400, 20)).ravel(),
            "dividend": 0.0, "ruonia": 10.0,
            "shares_factor": 1.0,
        }, index=idx)
        panel["adj_close"] = panel["close"]
        slow = pd.DataFrame(np.tile(np.arange(20.0), (400, 1)),
                            index=dates, columns=cols)            # frozen ranking
        fast = pd.DataFrame(rng.normal(size=(400, 20)),
                            index=dates, columns=cols)            # reshuffles daily
        listed = pd.DataFrame(True, index=dates, columns=cols)
        t_slow = _signal_weights_wide(slow, listed, 1.0).diff().abs().sum(axis=1).mean()
        t_fast = _signal_weights_wide(fast, listed, 1.0).diff().abs().sum(axis=1).mean()
        assert t_fast > t_slow * 10
