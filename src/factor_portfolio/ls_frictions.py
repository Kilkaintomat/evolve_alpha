"""Honest short-side frictions as post-hoc overlays on a long-short return series.

`factor_portfolio.backtest.run_long_short` prices an idealized dollar-neutral book: the
panel `ret` column is a total return (dividends already at the 0.87 long-tax rate), there
is no financing on the short leg, and the sale proceeds are ignored. The tradable book
(`factor_portfolio.tz_sim`) differs on exactly three cash flows:

  * short financing: the short's market value pays RUONIA + borrow_spread (ACT/365) while
    the sale proceeds sit in cash and earn RUONIA back, so the NET carry of the short leg
    is ~borrow_spread on its gross (the gross RUONIA+spread charge is the pessimistic
    bound when proceeds are not rebated);
  * short dividends: a short pays the FULL dividend to the lender, while the panel `ret`
    only debits 0.87 of it — the missing penalty is 0.13 * dividend on the short notional;
  * the Sharpe convention: tz_metrics reports Sharpe on the excess over RUONIA, while the
    idealized diagnostic reports raw Sharpe (in a 16-21% rate regime the two disagree by
    the sign).

The functions here compute those three corrections from the EXECUTED weights of a
BacktestResult (already lagged, so weight row t multiplies return row t) and the panel,
without re-running any simulation. All series are indexed by the weights' index.
"""
from __future__ import annotations

import os

import pandas as pd

DAYS_IN_YEAR = 365.0          # RUONIA accrual convention, matches tz_sim (ACT/365)
# short carry over RUONIA, annual; env-driven so the funding convention can switch
# together with tz_sim (ALPHA_BORROW_SPREAD=0 = evolve_strategies pair-book convention)
BORROW_SPREAD = float(os.environ.get("ALPHA_BORROW_SPREAD", "0.02"))
SHORT_CARRY = os.environ.get("ALPHA_SHORT_CARRY", "full")  # full | none, mirrors tz_sim
SHORT_DIV_TAX_GAP = 1.0 - 0.87  # short pays full dividend; ret already carries 0.87


def cal_day_frac(index: pd.Index) -> pd.Series:
    """Calendar-day gap to the previous bar over 365 (0 on the first bar).

    Mirrors tz_sim.build_tz_data: accrual covers weekends/holidays via the calendar gap.
    """
    days = (pd.Series(index, index=index).diff().dt.total_seconds() / 86400.0).fillna(0.0)
    return days / DAYS_IN_YEAR


def ruonia_daily(panel: pd.DataFrame, index: pd.Index) -> pd.Series:
    """Per-bar RUONIA growth rate aligned to *index* (rate% / 100 * cal_gap / 365)."""
    r = panel["ruonia"].groupby(level="begin").first().reindex(index).ffill().fillna(0.0)
    return r / 100.0 * cal_day_frac(index)


def short_gross(weights: pd.DataFrame) -> pd.Series:
    """Per-bar gross of the short leg: sum of |w| over negative weights."""
    return weights.clip(upper=0.0).abs().sum(axis=1)


def short_carry_cost(weights: pd.DataFrame, panel: pd.DataFrame, *,
                     borrow_spread: float = BORROW_SPREAD,
                     rebate_proceeds: bool = True) -> pd.Series:
    """Daily short-financing drag as a fraction of equity. Two distinct questions:

    rebate_proceeds=True — OVERLAY-ALPHA view: the sale proceeds earn RUONIA, which
    exactly funds the long leg's opportunity cost in a dollar-neutral book, so the net
    friction of self-financed shorting is borrow_spread on the short gross. Answers "is
    the signal profitable as an overlay, net of its own frictions?" (benchmark: zero).

    rebate_proceeds=False — VS-CASH view: charge the full RUONIA + spread on the short
    gross. For a gross-1x dollar-neutral book this equals the long leg's rate opportunity
    cost plus the borrow spread, i.e. exactly the excess-over-RUONIA convention of
    tz_metrics (the tz_sim algebra: excess = 0.5*Δret − 0.5*(r+spread)). Answers "does
    the deployable book beat parking the equity in deposits?".
    """
    if SHORT_CARRY == "none":
        # evolve_strategies pair-book convention: securities borrow is free, the charge
        # for engaged capital lives in the full book's RUONIA haircut (tz_sim)
        return pd.Series(0.0, index=weights.index, name="short_carry")
    frac = cal_day_frac(weights.index)
    rate = borrow_spread * frac
    if not rebate_proceeds:
        rate = rate + ruonia_daily(panel, weights.index)
    return (short_gross(weights) * rate).rename("short_carry")


def short_div_penalty(weights: pd.DataFrame, panel: pd.DataFrame, *,
                      tax_gap: float = SHORT_DIV_TAX_GAP) -> pd.Series:
    """Daily extra dividend cost of the short leg as a fraction of equity.

    The panel total return already debits shorts 0.87 * dividend; the lender is owed the
    full amount, so the missing piece is tax_gap (0.13) * dividend / close on the short
    notional, charged on the ex-date bar.
    """
    div = panel["dividend"].unstack("secid")
    close = panel["close"].unstack("secid")
    dy = (div / close).reindex(index=weights.index, columns=weights.columns).fillna(0.0)
    w_short = weights.clip(upper=0.0).abs()
    return (w_short * dy * tax_gap).sum(axis=1).rename("short_div_penalty")


def apply_frictions(net_returns: pd.Series, weights: pd.DataFrame, panel: pd.DataFrame, *,
                    borrow_spread: float = BORROW_SPREAD,
                    rebate_proceeds: bool = True) -> pd.Series:
    """Idealized LS net returns -> honest returns net of short carry and short dividends."""
    w = weights.reindex(net_returns.index)
    out = net_returns \
        - short_carry_cost(w, panel, borrow_spread=borrow_spread,
                           rebate_proceeds=rebate_proceeds).reindex(net_returns.index) \
        - short_div_penalty(w, panel).reindex(net_returns.index)
    return out.rename("net_honest")


def excess_over_ruonia(returns: pd.Series, panel: pd.DataFrame) -> pd.Series:
    """Excess of a FULL-CAPITAL return series over the RUONIA accrual.

    Use on tz_sim-style equity returns (cash leg included), matching the tz_metrics Sharpe
    basis. Do NOT apply to a dollar-neutral overlay (run_long_short net): there the cash
    leg is absent, the overlay PnL already IS the excess component (in tz_sim the LS book's
    cash ≈ equity earns RUONIA, and excess ≈ ls_pnl − carry − fees), so subtracting RUONIA
    again would double-count the rate.
    """
    return (returns - ruonia_daily(panel, returns.index)).rename("excess")
