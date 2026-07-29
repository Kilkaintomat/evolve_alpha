"""Window geometry, labels, oracle lag test and the TRAIN_END objective clip."""
from __future__ import annotations

from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from ts_alpha.config import TSAlphaConfig
from ts_alpha.dataset import make_labels, quarter_windows
from ts_alpha.exec_modes import mode_a_stream
from ts_alpha.signals import fit_predict_window, signal_from_m, walkforward_stock
from ts_alpha.tune import _fold_pnl, tune_windows
from foundation.scoring import sharpe_from_returns
from foundation.splits import TRAIN_END

CFG = replace(TSAlphaConfig(), train_bars=250, min_train_bars=120,
              inner_val_bars=40, first_trade_quarter="2017Q1")


def _dates(start="2016-01-01", end="2021-12-31") -> pd.DatetimeIndex:
    return pd.bdate_range(start, end)


class TestGeometry:
    def test_windows_respect_embargo(self):
        dates = _dates()
        windows = quarter_windows(dates, CFG)
        assert len(windows) >= 15
        pos = {d: i for i, d in enumerate(dates)}
        for w in windows:
            trade_start = pos[w.trade_dates[0]]
            # last labeled train bar strictly before trade start minus embargo
            assert pos[w.train_dates[-1]] <= trade_start - 1 - CFG.embargo
            # inner val is the tail of the labeled set
            assert list(w.inner_val_dates) == list(w.train_dates[-CFG.inner_val_bars:])
            # inner train stops embargo bars before inner val
            assert pos[w.inner_train_dates[-1]] <= pos[w.inner_val_dates[0]] - 1 - CFG.embargo
            # trade block is one calendar quarter
            assert w.trade_dates.to_period("Q").nunique() == 1
            assert len(w.train_dates) <= CFG.train_bars

    def test_embargo_bars_excluded_everywhere(self):
        dates = _dates()
        for w in quarter_windows(dates, CFG):
            pos = int(np.searchsorted(dates, w.trade_dates[0]))
            embargo_bars = set(dates[pos - CFG.embargo:pos])
            assert not embargo_bars & set(w.train_dates)
            assert not embargo_bars & set(w.inner_train_dates)
            assert not embargo_bars & set(w.inner_val_dates)

    def test_quarters_advance_without_overlap(self):
        windows = quarter_windows(_dates(), CFG)
        quarters = [w.quarter for w in windows]
        assert quarters == sorted(set(quarters))


class TestLabels:
    def test_ternary_bands(self):
        idx = pd.bdate_range("2020-01-01", periods=9)
        fwd = pd.Series([0.05, -0.05, 0.001, -0.001, 0.03, -0.03, 0.0, 0.06, np.nan],
                        index=idx)
        y, theta = make_labels(fwd, idx, band_q=0.5)
        assert set(y.dropna().unique()) <= {-1.0, 0.0, 1.0}
        assert (y[fwd.abs() > theta].dropna() == np.sign(fwd[fwd.abs() > theta])).all()
        assert (y[(fwd.abs() <= theta) & fwd.notna()] == 0).all()
        assert np.isnan(y.iloc[-1])

    def test_theta_from_given_rows_only(self):
        idx = pd.bdate_range("2020-01-01", periods=100)
        fwd = pd.Series(0.01, index=idx)
        fwd.iloc[50:] = 10.0                       # outside the train rows
        _, theta = make_labels(fwd, idx[:50], band_q=0.4)
        assert theta == pytest.approx(0.01)


def _synthetic_stock(seed: int, n: int = 1500) -> tuple[pd.Series, pd.DatetimeIndex]:
    rng = np.random.default_rng(seed)
    dates = _dates()[:n]
    ret = pd.Series(rng.normal(0.0, 0.02, len(dates)), index=dates)
    return ret, dates


PARAMS = {"num_leaves": 7, "min_data_in_leaf": 20, "learning_rate": 0.1,
          "feature_fraction": 1.0, "lambda_l2": 0.01,
          "band_q": 0.34, "q_sig": 0.0}


class TestOracleLag:
    """Replicates the project's lag audit in trade space: a feature equal to
    ret_{t+2} must be near-perfectly tradable under the protocol lag; a
    feature equal to ret_{t+1} must carry no edge."""

    def test_oracle_feature_wins(self):
        ret, _ = _synthetic_stock(1)
        fwd = ret.shift(-2)
        X = pd.DataFrame({"oracle": fwd})
        windows = quarter_windows(ret.index, CFG)
        # q_sig=0.5 drops the low-confidence half: what remains must be
        # near-perfect if the lag conventions are right
        sig = walkforward_stock(X, fwd, windows, {**PARAMS, "q_sig": 0.5}, CFG)
        s = sig["s"].reindex(ret.index).fillna(0.0)
        realized = ret.shift(-2).reindex(sig.index)
        traded = sig["s"] != 0
        acc = float((np.sign(realized[traded]) == sig["s"][traded]).mean())
        sharpe = sharpe_from_returns(mode_a_stream(s, ret, CFG.fee).values)
        assert acc > 0.85
        assert sharpe > 5.0

    def test_one_bar_late_feature_has_no_edge(self):
        ret, _ = _synthetic_stock(2)
        X = pd.DataFrame({"late": ret.shift(-1)})
        windows = quarter_windows(ret.index, CFG)
        sig = walkforward_stock(X, ret.shift(-2), windows, PARAMS, CFG)
        s = sig["s"].reindex(ret.index).fillna(0.0)
        realized = ret.shift(-2).reindex(sig.index)
        traded = sig["s"] != 0
        if int(traded.sum()) > 50:
            acc = float((np.sign(realized[traded]) == sig["s"][traded]).mean())
            assert 0.35 < acc < 0.65
        sharpe = sharpe_from_returns(mode_a_stream(s, ret, CFG.fee).values)
        assert abs(sharpe) < 2.5


class TestTrainEndClip:
    def test_fold_pnl_never_earns_past_train_end(self):
        dates = pd.bdate_range("2018-01-01", "2023-06-30")
        rng = np.random.default_rng(3)
        ret = pd.Series(rng.normal(0.0, 0.02, len(dates)), index=dates)
        fwd = ret.shift(-2)
        X = pd.DataFrame({"oracle": fwd})
        cfg = replace(CFG, tune_first_quarter="2022Q4", tune_last_quarter="2022Q4")
        tw = tune_windows(dates, cfg)
        assert len(tw) == 1
        pnl = _fold_pnl(X, fwd, ret, tw[0], PARAMS, cfg)
        assert pnl.index.max() <= TRAIN_END
        # the same signals DO earn into 2023 without the clip
        m, thr, _ = fit_predict_window(X, fwd, tw[0], PARAMS, seed=cfg.seed)
        s = signal_from_m(m, thr).reindex(ret.index).fillna(0.0)
        unclipped = mode_a_stream(s, ret, cfg.fee)
        assert (unclipped.loc[unclipped.index > TRAIN_END] != 0).any()
