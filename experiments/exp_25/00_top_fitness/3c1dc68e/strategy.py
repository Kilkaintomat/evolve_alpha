from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_CORR, SHIFT, TS_MEAN, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction: Unstacking to wide format for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = SHIFT(c, 1)
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Intraday Pressure: Standardized price divergence relative to VWAP
    # Captured as (Close - VWAP) to represent liquidity-driven mean-reversion
    intraday_pressure = (c - vwap) / (c + 1e-9)

    # 2. Overnight Gap: Captures liquidity shifts from close to open
    gap = (o / (c_prev + 1e-9)) - 1.0
    
    # 3. Liquidity/Trend Conditioning: Correlation between returns and volume
    ret_vol_corr = TS_CORR(ret, v, 20)

    # 4. Liquidity Risk Filter: Amihud-lite (absolute return per unit volume)
    # Suppresses high-churn/low-liquidity names that increase turnover
    amihud = np.abs(ret) / (val + 1e-9)
    liquidity_filter = 1.0 / (TS_MEAN(amihud, 20) + 1e-9)

    # 5. Integrated Signal Construction
    # Combine pressure and gap legs, filtered by liquidity and conviction
    raw_signal = (intraday_pressure + gap) * ret_vol_corr * liquidity_filter

    # 6. Persistence Enforcement: 60-day DECAYLINEAR for stability
    smoothed_alpha = DECAYLINEAR(raw_signal, 60)

    # 7. Non-linear amplification of signal dispersion
    # SIGNEDPOWER(2.0) spreads the distribution to improve RankIC/RankICIR
    final_alpha = SIGNEDPOWER(smoothed_alpha, 2.0)

    # 8. Final cross-sectional ranking
    return RANK(final_alpha)