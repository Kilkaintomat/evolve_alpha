from __future__ import annotations
import pandas as pd
from helper import REGBETA, EMA, RANK, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data to wide format for cross-sectional processing
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    close = panel['close'].unstack('secid')
    val = panel['value'].unstack('secid')

    # Idiosyncratic Momentum: 90-day beta-residualized return
    # Isolates pure company-specific performance from market index movements
    beta = REGBETA(ret, mkt_ret, 90)
    resid_ret = ret - beta.shift(1) * mkt_ret
    mom_factor = resid_ret.rolling(90).mean()

    # Mean-Reversion Component: Distance from 252-day moving average
    # Provides a contrarian signal to capture potential overextended price moves
    ma252 = close.rolling(252).mean()
    rev_factor = -(close / ma252 - 1.0)

    # Liquidity Filter: Amihud illiquidity rank
    # Penalizes names with excessive volatility relative to their trading value
    amihud = (ret.abs() / (val + 1e-12)).rolling(60).mean()
    liq_penalty = RANK(amihud)

    # Signal Synthesis: Combine momentum and mean-reversion, adjusted by liquidity
    # The liquidity penalty acts as a gate against low-quality, high-cost trends
    raw_signal = (RANK(mom_factor) + RANK(rev_factor)) / (1.0 + liq_penalty)

    # Signal Smoothing: 250-day EMA forces slow, persistent rank transitions
    # High smoothing window ensures low turnover and stable book holding profiles
    smoothed_signal = EMA(raw_signal, 250)

    # Final cross-sectional normalization for stable long-only top-K book
    return RANK(smoothed_signal)