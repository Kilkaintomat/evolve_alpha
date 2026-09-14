from __future__ import annotations
import pandas as pd
from helper import TS_MAX, TS_MIN, ZSCORE, TS_MEAN, REGBETA, LOG, RANK, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for efficient cross-sectional processing
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vol_scaler = 1.0 / (TS_STD(ret, 60) + 1e-12)

    # Use 30-bar window for stochastic channel to better capture short-term reversion
    window = 30
    denom = TS_MAX(h, window) - TS_MIN(lo, window) + 1e-12
    stoch = (c - TS_MIN(lo, window)) / denom

    # Log-transform volume ratio to compress extreme liquidity spikes
    rel_vol = LOG(v / (TS_MEAN(v, 60) + 1e-12) + 1.0)

    # Calculate residual return with 10-bar window, volatility-adjusted
    beta = REGBETA(ret, mkt, 10)
    residual = (ret - (beta.shift(1) * mkt)) * vol_scaler

    # Normalize components individually before combination for balanced contribution
    # This prevents the raw scale of volume or stoch from overriding the residual
    rank_stoch = RANK(stoch)
    rank_vol = RANK(rel_vol)
    rank_resid = RANK(residual)

    # Combine normalized signals into a single cross-sectional alpha
    combined = rank_stoch + rank_vol + rank_resid

    # Final EMA smoothing to maintain persistence while minimizing high-frequency turnover
    return RANK(EMA(combined, 5))