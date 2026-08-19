from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary price and volume components
    adj_c = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    hi = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # Calculate idiosyncratic returns for momentum component
    ret = adj_c / SHIFT(adj_c, 1) - 1
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - beta.shift(1) * mkt_ret

    # Momentum: 60-day idiosyncratic trend
    momentum = res_ret.rolling(60).mean()

    # Overnight gap reversal: mean reversion of the gap between yesterday's close and today's open
    gap = (o / SHIFT(adj_c, 1)) - 1
    gap_reversal = -1.0 * gap

    # Liquidity-weighted Parkinson volatility for dynamic scaling
    parkinson = (hi / lo).rolling(20).mean()
    liquidity = val / (vol + 1e-9)
    # Scalar decreases signal strength for illiquid or highly volatile assets
    vol_scaler = 1.0 / (parkinson * (liquidity.rolling(20).mean() + 1e-9))

    # Combine mechanisms: momentum for trend capture, gap reversal for microstructure
    raw_signal = (momentum * 0.5 + gap_reversal * 0.5) * vol_scaler

    # Smooth using dual decay to stabilize signal turnover
    smoothed_signal = DECAYLINEAR(raw_signal, 40)

    # Final cross-sectional ranking
    return ZSCORE(smoothed_signal)