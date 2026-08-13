from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, TS_MEAN, REGBETA, SIGN
from seed_pools.ops import INDNEUTRALIZE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract wide format data for cross-sectional operations
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    sector = panel['sector'].unstack('secid')
    
    # Microstructure signal: VWAP divergence (Close vs VWAP) captures order flow pressure
    # We use a 5-bar mean to reduce noise.
    pressure = (c - vwap) / (c + 1e-9)
    pressure_smooth = pressure.rolling(5).mean()

    # Sector neutralization to isolate idiosyncratic stock behavior
    # Industry-neutralized signals benefit from lower cross-sector noise.
    neut_signal = INDNEUTRALIZE(pressure_smooth, sector)

    # Apply DECAYLINEAR to enforce signal persistence and reduce turnover
    # A 30-period window balances responsiveness with structural stability.
    decayed_signal = DECAYLINEAR(neut_signal, 30)

    # Beta-neutralization using REGBETA to remove market-wide exposure
    # This targets the alpha to pure idiosyncratic performance (B2 metrics).
    beta = REGBETA(ret, mkt_ret, 250)
    beta_neutral_signal = decayed_signal - (beta * mkt_ret)

    # Final cross-sectional ranking to produce the alpha factor
    # Rank ensures valid long-only book construction.
    return RANK(beta_neutral_signal)