from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = c.shift(1)
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Intraday Pressure: Standardized price divergence relative to VWAP
    # Captured as (Close - VWAP) to represent liquidity-driven mean-reversion
    intraday_pressure = (c - vwap) / (c + 1e-9)

    # 2. Overnight Gap: Captures liquidity shifts from close to open
    # Adds a distinct mechanism outside intraday microstructure
    gap = (o / (c_prev + 1e-9)) - 1.0

    # 3. Liquidity/Trend Conditioning: Correlation between returns and volume
    # Used to sign the pressure: positive corr suggests momentum, negative suggests reversion
    ret_vol_corr = TS_CORR(ret, v, 20)

    # 4. Integrated Signal Construction
    # Combine intraday pressure with gap behavior, conditioned by ret-vol correlation
    # This hybridizes mean-reversion and momentum for better signal selection
    raw_signal = (intraday_pressure + gap) * np.sign(ret_vol_corr + 1e-9)

    # 5. Persistence Enforcement: 20-day DECAYLINEAR for responsiveness
    # Balancing signal decay to prevent lag while maintaining rank stability
    smoothed_alpha = DECAYLINEAR(raw_signal, 20)

    # 6. Final cross-sectional ranking
    # RANK ensures ordinal stability and keeps the alpha robust to scale
    return RANK(smoothed_alpha)