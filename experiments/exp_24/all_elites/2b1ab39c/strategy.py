from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, EMA, REGBETA, SHIFT
from seed_pools.ops import INDNEUTRALIZE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract wide format data for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    sector = panel['sector'].unstack('secid')
    
    # Microstructure signal: VWAP divergence (Close vs VWAP) captures order flow pressure
    # We use a 90-day EMA to significantly reduce turnover compared to a 5-day window.
    pressure = (c - vwap) / (c + 1e-9)
    pressure_smooth = EMA(pressure, 90)

    # Overnight gap signal: captures information diffusion not present in intraday vwap
    gap = (o - SHIFT(c, 1)) / (SHIFT(c, 1) + 1e-9)
    gap_smooth = EMA(gap, 90)

    # Combine signals into a composite alpha factor
    raw_signal = pressure_smooth + gap_smooth

    # Sector neutralization to isolate idiosyncratic stock behavior
    # Industry-neutralized signals benefit from lower cross-sector noise.
    neut_signal = INDNEUTRALIZE(raw_signal, sector)

    # Apply DECAYLINEAR to enforce signal persistence and reduce turnover
    # Extended window maintains structural stability.
    decayed_signal = DECAYLINEAR(neut_signal, 60)

    # Beta-neutralization using REGBETA to remove market-wide exposure
    # This targets the alpha to pure idiosyncratic performance.
    beta = REGBETA(ret, mkt_ret, 250)
    beta_neutral_signal = decayed_signal - (beta * mkt_ret)

    # Final cross-sectional ranking to produce the alpha factor
    # Rank ensures valid long-only book construction.
    return RANK(beta_neutral_signal)