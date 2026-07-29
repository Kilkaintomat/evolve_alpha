"""ТЗ.txt simulator invariants, point by point.

п.8 rebalance only on composition change; п.9 decide t / fill t+1 and the 1% step;
п.10 20% per-name cap and RUONIA on cash; п.11 dividend * 0.87 to cash on the ex-date;
п.12 splits scale shares on the rebase day; п.14 commission 0.03% on traded notional.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from factor_portfolio.tz_sim import (
    TZParams, TZPortfolioSim, build_tz_data, simulate_span, target_weights_long,
)


def _mk_panel(n_bars=40, n_names=4, price=100.0, ruonia=0.0, seed=1):
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2019-01-07", periods=n_bars, freq="B")
    cols = [f"S{i}" for i in range(n_names)]
    px = pd.DataFrame(price * np.exp(np.cumsum(rng.normal(0, 0.005, (n_bars, n_names)), axis=0)),
                      index=dates, columns=cols)
    long_px = px.stack()
    long_px.index.names = ["begin", "secid"]
    pan = pd.DataFrame({"close": long_px, "adj_close": long_px, "dividend": 0.0,
                        "shares_factor": 1.0, "ruonia": ruonia,
                        "ret": long_px.groupby(level="secid").pct_change()})
    return pan, px


def _flat_factor(px, top):
    """Constant scores: top names always selected -> single initial rebalance."""
    f = pd.DataFrame(np.nan, index=px.index, columns=px.columns)
    for i, c in enumerate(px.columns):
        f[c] = float(len(px.columns) - i) if i < top else 0.0
    return f


class TestExecutionTiming:
    def test_first_fill_is_second_bar(self):
        """Decision from bar0 signal fills on bar1 (п.9: день в день не случается сделка)."""
        pan, px = _mk_panel()
        f = _flat_factor(px, 2)
        out = simulate_span(pan, f, params=TZParams(top_k=2))
        assert out["fee"].iloc[0] == 0.0          # no same-day trade
        assert out["fee"].iloc[1] > 0.0           # fill happens on the next bar
        assert out["n_held"].iloc[0] == 0
        assert out["n_held"].iloc[1] == 2

    def test_commission_rate(self):
        """п.14: fee = 0.03% of traded notional on the fill day."""
        pan, px = _mk_panel(ruonia=0.0)
        f = _flat_factor(px, 2)
        out = simulate_span(pan, f, params=TZParams(top_k=2), capital=1e9)
        eq0 = 1e9
        expected = eq0 * (0.5 + 0.5) * 0.0003     # two names, half the book each... w=min(1/2,0.2)
        # per-name weight = min(1/2, 0.20) = 0.20 -> invested 40%, fee = 0.4*eq*0.0003
        assert out["fee"].iloc[1] == pytest.approx(0.4 * eq0 * 0.0003, rel=1e-6)


class TestCapsAndCash:
    def test_per_name_cap_20pct(self):
        """п.10: top-2 book still holds at most 20% per name; the rest sits in cash."""
        pan, px = _mk_panel(ruonia=0.0)
        f = _flat_factor(px, 2)
        out = simulate_span(pan, f, params=TZParams(top_k=2))
        assert out["cash_frac"].iloc[2] == pytest.approx(0.6, abs=0.02)

    def test_ruonia_accrual_on_idle_cash(self):
        """п.10: with no positions the equity compounds at RUONIA (annual % / 365)."""
        pan, px = _mk_panel(n_bars=30, ruonia=36.5)
        f = pd.DataFrame(np.nan, index=px.index, columns=px.columns)  # never trade
        out = simulate_span(pan, f, params=TZParams(top_k=2), capital=1e9)
        cal_days = (px.index[-1] - px.index[0]).days
        assert out["equity"].iloc[-1] / 1e9 == pytest.approx(
            np.prod([1 + 36.5 / 100 / 365 * d for d in
                     pd.Series(px.index).diff().dt.days.dropna()]), rel=1e-9)
        assert out["equity"].iloc[-1] > 1e9 * (1 + 0.0005 * cal_days / 2)


class TestCompositionRebalance:
    def test_no_trades_while_composition_stable(self):
        """п.8: after the initial fill, a constant top set trades nothing."""
        pan, px = _mk_panel(n_bars=60)
        f = _flat_factor(px, 2)
        out = simulate_span(pan, f, params=TZParams(top_k=2))
        assert out["fee"].iloc[2:].sum() == 0.0   # weights drift, никаких перекладок

    def test_composition_change_triggers_realignment(self):
        """п.8: adding a name realigns the book; the fill lands exactly one bar after."""
        pan, px = _mk_panel(n_bars=60, n_names=4)
        f = _flat_factor(px, 2)
        # from bar 30 the factor promotes S2 into the set
        f.iloc[30:, 2] = 10.0
        out = simulate_span(pan, f, params=TZParams(top_k=2))
        assert out["fee"].iloc[30] == 0.0         # decision day itself trades nothing (п.9)
        assert out["fee"].iloc[31] > 0.0          # fill on the next bar
        assert out["n_held"].iloc[35] == 2


class TestDividendsAndSplits:
    def test_dividend_credits_87pct(self):
        """п.11: held through the ex-date -> cash += shares * div * 0.87."""
        pan, px = _mk_panel(n_bars=20, ruonia=0.0)
        d = px.index[10]
        pan.loc[(d, "S0"), "dividend"] = 10.0
        f = _flat_factor(px, 1)
        p = TZParams(top_k=1)
        out = simulate_span(pan, f, params=p, capital=1e9)
        px_fill = px.iloc[1, 0]
        shares = (0.2 * (1e9 * (1 + 0))) / px_fill * (1 - 0)   # 20% cap of equity at fill
        # equity jump on ex-date ~ shares * div * 0.87 plus the price move
        ret_px = px.iloc[10, 0] / px.iloc[9, 0] - 1
        eq_gain = out["equity"].iloc[10] - out["equity"].iloc[9]
        pos_val = shares * px.iloc[9, 0]
        assert eq_gain == pytest.approx(pos_val * ret_px + shares * 10.0 * 0.87, rel=1e-3)

    def test_split_scales_shares_value_preserving(self):
        """п.12: на сырых котировках число акций умножается на коэффициент, счёт непрерывен."""
        pan, px = _mk_panel(n_bars=20, ruonia=0.0)
        d = px.index[12]
        # 10:1 split: price divides by 10 from day 12, shares_factor steps to 10
        for c in ["S0"]:
            pan.loc[pd.IndexSlice[d:, c], "close"] /= 10.0
            pan.loc[pd.IndexSlice[d:, c], "shares_factor"] = 10.0
        f = _flat_factor(px, 1)
        out = simulate_span(pan, f, params=TZParams(top_k=1), continuous_prices=False)
        rets = out["equity"].pct_change().abs()
        assert rets.iloc[12] < 0.05               # no 10x jump or -90% crash in equity

    def test_continuous_panel_needs_no_share_rescaling(self):
        """Панель build_panel уже в непрерывных единицах: сплит не двигает ни цену, ни счёт.

        Коэффициент сплита в такой панели стоит, а котировка не перебазируется. Если
        симулятор всё равно умножит число акций, счёт подскочит в десять раз.
        """
        pan, px = _mk_panel(n_bars=20, ruonia=0.0)
        d = px.index[12]
        pan.loc[pd.IndexSlice[d:, "S0"], "shares_factor"] = 10.0   # цена НЕ делится
        f = _flat_factor(px, 1)
        out = simulate_span(pan, f, params=TZParams(top_k=1))
        assert float(out["equity"].pct_change().abs().iloc[12]) < 0.05


class TestTargetWeights:
    def test_topk_equal_weight_with_cap(self):
        """п.10: даже маленькая книга держит не более 20% в имени; остаток в RUONIA."""
        scores = np.array([5.0, 4.0, 3.0, 2.0, np.nan])
        w = target_weights_long(scores, np.array([True] * 5), TZParams(top_k=3))
        assert w[:3].tolist() == pytest.approx([0.2] * 3)
        assert w[3] == 0.0 and w[4] == 0.0
        w10 = target_weights_long(np.arange(30.0), np.array([True] * 30), TZParams(top_k=30))
        assert w10.max() == pytest.approx(1 / 30)

    def test_untradeable_excluded(self):
        scores = np.array([5.0, 4.0, 3.0])
        w = target_weights_long(scores, np.array([True, False, True]), TZParams(top_k=2))
        assert w[1] == 0.0 and w[0] > 0 and w[2] > 0


class TestLongShortBook:
    """п.10 'стратегия шорты': top-K long + bottom-K short, dollar-neutral 100/100."""

    def _ls(self, **kw):
        return TZParams(top_k=1, side="long_short", **kw)

    def test_dollar_neutral_positions(self):
        """After the first fill the book holds +1 long and -1 short of ~equal notional."""
        pan, px = _mk_panel(n_bars=30, n_names=4, ruonia=0.0)
        f = _flat_factor(px, 2)                       # scores: S0 best ... S3 worst
        pan_data = build_tz_data(pan)
        sim = TZPortfolioSim(pan_data)
        scores = f.reindex(index=pan_data.dates, columns=pan_data.names).values
        sim.run(0, 5, self._ls(), scores)
        longs = np.flatnonzero(sim.shares > 0)
        shorts = np.flatnonzero(sim.shares < 0)
        assert len(longs) == 1 and len(shorts) == 1
        px_now = pan_data.close_ffill[4]
        long_mv = float((sim.shares[longs] * px_now[longs]).sum())
        short_mv = float((-sim.shares[shorts] * px_now[shorts]).sum())
        assert long_mv == pytest.approx(short_mv, rel=0.05)      # ~dollar-neutral
        # k=1 leg weight hits the п.10 per-name cap: min(1/1, 0.20) = 20% of equity
        assert long_mv == pytest.approx(0.2e9, rel=0.05)

    def test_short_pays_full_dividend(self):
        """п.11 for shorts: the borrower reimburses the FULL dividend (no 0.87 shield)."""
        pan, px = _mk_panel(n_bars=20, n_names=4, ruonia=0.0)
        div_day = px.index[10]
        pan.loc[(div_day, "S3"), "dividend"] = 5.0    # S3 is the shorted (worst) name
        # _flat_factor(px, 2) ties all non-top names at 0.0; with that tie,
        # target_weights_long_short's stable ascending sort ranks S2 (not S3) as the
        # single worst name, so S3 never gets shorted. Use strictly monotonic scores
        # so S3 is unambiguously the bottom-1 short leg.
        f = pd.DataFrame({c: float(len(px.columns) - i) for i, c in enumerate(px.columns)},
                          index=px.index)
        data = build_tz_data(pan)
        sim = TZPortfolioSim(data)
        scores = f.reindex(index=data.dates, columns=data.names).values
        i_div = int(data.dates.get_loc(div_day))
        sim.run(0, i_div, self._ls(borrow_spread=0.0), scores)
        short_shares = float(sim.shares[list(data.names).index("S3")])
        assert short_shares < 0
        cash_before = sim.cash
        sim.run(i_div, i_div + 1, self._ls(borrow_spread=0.0), scores)
        # cash moved by the FULL dividend debit (position unchanged that day)
        assert sim.cash - cash_before == pytest.approx(short_shares * 5.0, rel=1e-9)

    def test_borrow_fee_accrues_on_short_value(self):
        """Short carry = (RUONIA + spread) x short_mv x days/365, deducted daily."""
        pan, px = _mk_panel(n_bars=30, n_names=4, ruonia=0.0)
        f = _flat_factor(px, 2)
        data = build_tz_data(pan)
        scores = f.reindex(index=data.dates, columns=data.names).values
        # two identical sims, spread 0 vs 36.5% (=0.1%/calendar day) — difference is pure carry
        sim0, sim1 = TZPortfolioSim(data), TZPortfolioSim(data)
        sim0.run(0, 20, self._ls(borrow_spread=0.0), scores)
        sim1.run(0, 20, self._ls(borrow_spread=0.365), scores)
        eq0, eq1 = sim0.equity(19), sim1.equity(19)
        assert eq0 > eq1                                          # carry costs money
        # 0.1%/cal day x 0.2e9 short mv (k=1 leg capped at 20%) x ~24 cal days ≈ 4.8 MRUB
        assert (eq0 - eq1) / 1e9 == pytest.approx(0.0048, abs=0.002)

    def test_sign_flip_triggers_rebalance(self):
        """A name moving long -> short is a composition change (п.8) and must trade."""
        pan, px = _mk_panel(n_bars=30, n_names=4, ruonia=0.0)
        f = pd.DataFrame(2.0, index=px.index, columns=px.columns)   # neutral middle
        f.iloc[:, 0], f.iloc[:, 3] = 4.0, 1.0        # S0 best (long), S3 worst (short)
        flip = 15
        f.iloc[flip:, 0], f.iloc[flip:, 3] = 1.0, 4.0  # swap: S0 worst, S3 best
        out = simulate_span(pan, f, params=self._ls())
        # fills happen at start and right after the flip decision
        assert out["fee"].iloc[flip + 1] > 0.0
        data = build_tz_data(pan)
        sim = TZPortfolioSim(data)
        scores = f.reindex(index=data.dates, columns=data.names).values
        sim.run(0, flip + 2, self._ls(), scores)
        assert sim.shares[0] < 0 and sim.shares[3] > 0

    def test_long_only_unchanged_by_default(self):
        """Regression guard: side='long' path must not short anything."""
        pan, px = _mk_panel(n_bars=30, n_names=4, ruonia=0.0)
        f = _flat_factor(px, 2)
        out = simulate_span(pan, f, params=TZParams(top_k=2))
        data = build_tz_data(pan)
        sim = TZPortfolioSim(data)
        scores = f.reindex(index=data.dates, columns=data.names).values
        sim.run(0, 10, TZParams(top_k=2), scores)
        assert (sim.shares >= 0).all()
        assert out["equity"].iloc[-1] > 0


class TestSignalWeightScheme:
    """Report-_2 continuous transformer: s in [-1,1], w = s/sum|s|, money-balanced."""

    def _p(self):
        return TZParams(weight_scheme="signal", borrow_spread=0.0)

    def test_weights_money_balanced_and_signed(self):
        from factor_portfolio.tz_sim import target_weights_signal
        rng = np.random.default_rng(2)
        scores = rng.standard_normal(20)
        w = target_weights_signal(scores, np.ones(20, dtype=bool), self._p())
        assert abs(w.sum()) < 1e-9                    # centered: beta ~ 0 by construction
        assert abs(np.abs(w).sum() - 1.0) < 1e-9      # gross = 100% of equity
        assert w[np.argmax(scores)] > 0 > w[np.argmin(scores)]
        assert np.abs(w).max() <= 0.20 + 1e-12        # п.10 cap

    def test_continuous_entry_scales_with_confidence(self):
        from factor_portfolio.tz_sim import target_weights_signal
        scores = np.arange(10, dtype=float)
        w = target_weights_signal(scores, np.ones(10, dtype=bool), self._p())
        mags = np.abs(w)
        assert mags[9] > mags[6] > mags[5]            # deeper rank -> bigger stake

    def test_book_trades_and_holds_shorts(self):
        pan, px = _mk_panel(n_bars=30, n_names=6, ruonia=0.0)
        f = _flat_factor(px, 3)
        data = build_tz_data(pan)
        sim = TZPortfolioSim(data)
        scores = f.reindex(index=data.dates, columns=data.names).values
        sim.run(0, 10, self._p(), scores)
        assert (sim.shares > 0).any() and (sim.shares < 0).any()
        px_now = data.close_ffill[9]
        long_mv = float(np.where(sim.shares > 0, sim.shares * px_now, 0.0).sum())
        short_mv = float(np.where(sim.shares < 0, -sim.shares * px_now, 0.0).sum())
        assert long_mv == pytest.approx(short_mv, rel=0.10)   # ~dollar-neutral

    def test_small_weight_drift_does_not_churn(self):
        """п.9: непрерывные веса пересматриваются, но дельты < 1% не исполняются."""
        pan, px = _mk_panel(n_bars=40, n_names=6, ruonia=0.0, seed=4)
        f = _flat_factor(px, 3)                       # constant scores -> constant targets
        out = simulate_span(pan, f, params=self._p())
        assert out["fee"].iloc[1] > 0                 # initial build trades
        assert float(out["fee"].iloc[3:].sum()) == 0.0  # then price drift stays under step
