from __future__ import annotations
import pandas as pd
from helper import SHIFT, EMA, REGBETA, DECAYLINEAR, RANK, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack dataframes for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Capture Price Pressure: VWAP deviation plus overnight gap
    # VWAP relative to close identifies liquidity-driven intraday pressure
    pressure = (vwap / (c + 1e-9)) - 1.0
    gap = (c / (SHIFT(o, 1) + 1e-9)) - 1.0
    raw_signal = pressure + 0.5 * gap

    # 2. Beta Neutralization: Isolate idiosyncratic skill
    # Using a 252-day window to maintain stable beta estimates across regimes
    beta = REGBETA(ret, mkt_ret, 252)
    alpha_signal = raw_signal - (beta.shift(1) * mkt_ret)

    # 3. Volume Scaling: Use rank-based scaling to replace noisy volume ratios
    # Reduces sensitivity to extreme volume outliers during market turbulence
    vol_norm = RANK(v) / (RANK(TS_MEAN(v, 20)) + 1e-9)
    norm_signal = alpha_signal / (vol_norm + 1e-9)

    # 4. Liquidity Condition: Filter by recent turnover ratio
    # Controls for slippage by dampening signals in low-liquidity environments
    liquidity_filter = 1.0 / (turnover.rolling(20).mean() + 1e-9)
    filtered_signal = norm_signal * liquidity_filter

    # 5. Adaptive Smoothing: Two-stage decay to improve signal consistency
    # Replacing static EMA(130) with a responsive decay followed by moderate EMA
    decayed = DECAYLINEAR(filtered_signal, 10)
    smoothed = EMA(decayed, 40)
    
    # Final ranking for stable long-only book construction
    return RANK(smoothed)