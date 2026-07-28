"""2026-07-02 protocol changes: ТЗ execution lag, Calmar-default fitness, AST dedup.

The backtest must earn returns starting two bars after the signal (decide at t, fill at the
close of t+1); validate must emit a `fitness` key equal to Calmar by default and to Sharpe
under ALPHA_FITNESS_METRIC=sharpe; structural near-clones must collapse to one representative
while legitimately different factors survive.
"""
from __future__ import annotations

import numpy as np
import pytest
import pandas as pd

from factor_portfolio.backtest import run_long_short
from factor_research.dedup import code_similarity, dedup_codes
from foundation.eval_protocol import EVAL_PROTOCOL


def _panel(n_bars: int = 120, n_names: int = 6, seed: int = 11) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2022-01-03", periods=n_bars, freq="B")
    cols = [f"S{i}" for i in range(n_names)]
    px = pd.DataFrame(100 * np.exp(np.cumsum(rng.normal(0, 0.01, (n_bars, n_names)), axis=0)),
                      index=dates, columns=cols)
    long_px = px.stack()
    long_px.index.names = ["begin", "secid"]
    return pd.DataFrame({"adj_close": long_px,
                         "close": long_px,
                         "dividend": 0.0,
                         "shares_factor": 1.0,
                         "ruonia": 10.0,
                         "ret": long_px.groupby(level="secid").pct_change()})


class TestExecutionLag:
    def test_protocol_defaults(self):
        assert EVAL_PROTOCOL.exec_lag_bars == 2
        assert EVAL_PROTOCOL.ic_skip_bars == 1

    def test_first_earned_bar_is_t_plus_2(self):
        """A one-bar impulse factor at bar k must move PnL first at bar k+2."""
        panel = _panel()
        ret = panel["ret"].unstack("secid")
        factor = pd.DataFrame(np.nan, index=ret.index, columns=ret.columns)
        k = 60
        factor.iloc[k] = [1.0, -1.0, 0.5, -0.5, 0.25, -0.25]   # book exists only on bar k
        bt = run_long_short(factor, panel, basis="raw", commission_bps=0.0,
                            mask_untradeable=False)
        nz = bt.gross_returns[bt.gross_returns.abs() > 1e-15]
        assert len(nz) == 1
        assert nz.index[0] == ret.index[k + EVAL_PROTOCOL.exec_lag_bars]

    def test_exec_lag_override(self):
        panel = _panel()
        ret = panel["ret"].unstack("secid")
        factor = pd.DataFrame(np.nan, index=ret.index, columns=ret.columns)
        factor.iloc[60] = [1.0, -1.0, 0.5, -0.5, 0.25, -0.25]
        bt = run_long_short(factor, panel, basis="raw", commission_bps=0.0,
                            mask_untradeable=False, exec_lag=1)
        nz = bt.gross_returns[bt.gross_returns.abs() > 1e-15]
        assert nz.index[0] == ret.index[61]


class TestFitnessCriterion:
    def test_default_fitness_is_f4_minus_the_regularizer(self, monkeypatch):
        import importlib
        import alpha_factors.validate as v
        monkeypatch.delenv("ALPHA_FITNESS_METRIC", raising=False)
        monkeypatch.setenv("ALPHA_MARKET_CLEAN", "noresid")   # synthetic panel has no mkt_ret
        importlib.reload(v)
        panel = _panel(260, 8)
        ret = panel["ret"].unstack("secid")
        factor = ret.rolling(20, min_periods=10).sum().rank(axis=1, pct=True)
        out = v.validate(panel, factor)
        assert out["is_valid"] == 1.0
        # приспособленность = ядро варианта минус общий регуляризатор оборота (П-18)
        assert out["fitness"] == pytest.approx(out["fitness_core"] - out["turnover_reg"])
        assert out["fitness_core"] == pytest.approx(out["rank_icir_recency"])

    def test_f1_switch_scores_the_book_pnl(self, monkeypatch):
        import importlib
        import alpha_factors.validate as v
        monkeypatch.setenv("ALPHA_FITNESS_METRIC", "f1_net_pnl")
        monkeypatch.setenv("ALPHA_MARKET_CLEAN", "noresid")
        importlib.reload(v)
        panel = _panel(260, 8)
        ret = panel["ret"].unstack("secid")
        factor = ret.rolling(20, min_periods=10).sum().rank(axis=1, pct=True)
        out = v.validate(panel, factor)
        assert out["fitness_core"] == pytest.approx(out["net_pnl"])
        assert out["fitness"] == pytest.approx(out["net_pnl"] - out["turnover_reg"])
        monkeypatch.delenv("ALPHA_FITNESS_METRIC", raising=False)
        importlib.reload(v)


MOM = '''
def entrypoint(panel):
    px = panel["adj_close"].unstack("secid")
    return (px.shift(21) / px.shift(252) - 1.0).rank(axis=1, pct=True)
'''
# The typical LLM near-clone: docstring added, variables renamed, a window nudged 252 -> 250,
# statement layout preserved. Restructured statements count as a genuinely new form.
MOM_CLONE = '''
def entrypoint(panel):
    """Momentum with a slightly different lookback."""
    prices = panel["adj_close"].unstack("secid")
    return (prices.shift(21) / prices.shift(250) - 1.0).rank(axis=1, pct=True)
'''
REVERSAL = '''
def entrypoint(panel):
    px = panel["adj_close"].unstack("secid")
    return -(px / px.shift(21) - 1.0).rank(axis=1, pct=True)
'''


class TestAstDedup:
    def test_clone_detected(self):
        assert code_similarity(MOM, MOM_CLONE) >= 0.9

    def test_different_factor_kept(self):
        assert code_similarity(MOM, REVERSAL) < 0.9

    def test_greedy_keeps_best(self):
        codes = {"a": MOM, "b": MOM_CLONE, "c": REVERSAL}
        scores = {"a": 1.0, "b": 2.0, "c": 0.5}
        kept, dropped = dedup_codes(codes, scores, threshold=0.9)
        assert kept == ["b", "c"]           # clone cluster keeps the higher score
        assert dropped["a"]["dup_of"] == "b"
