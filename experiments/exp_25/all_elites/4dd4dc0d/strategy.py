from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_CORR, SHIFT, TS_MEAN, SIGNEDPOWER, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction: Unstacking to wide format for cross-sectional processing
    # Using adj_close for returns calculation to maintain consistency with price momentum
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = SHIFT(c, 1)
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Intraday Pressure: Standardized price divergence relative to VWAP
    # Scaled by rolling volatility to stabilize across different market regimes
    raw_pressure = (c - vwap) / (c + 1e-9)
    intraday_pressure = raw_pressure / (TS_STD(raw_pressure, 20) + 1e-9)

    # 2. Overnight Gap: Captures liquidity shifts from close to open
    raw_gap = (o / (c_prev + 1e-9)) - 1.0
    gap = raw_gap / (TS_STD(raw_gap, 20) + 1e-9)
    
    # 3. Liquidity/Trend Conditioning: Correlation between returns and volume
    # Keeps the volume-return relationship as a structural filter
    ret_vol_corr = TS_CORR(ret, v, 20)

    # 4. Liquidity Risk Filter: Amihud (absolute return per unit volume)
    # Extended window to 60 days to capture longer-term liquidity regimes effectively
    amihud = np.abs(ret) / (val + 1e-9)
    liquidity_filter = 1.0 / (TS_MEAN(amihud, 60) + 1e-9)

    # 5. Integrated Signal Construction
    # Combine pressure and gap, filtered by liquidity and conviction
    # The goal is to isolate alpha from high-frequency microstructure noise
    raw_signal = (intraday_pressure + gap) * ret_vol_corr * liquidity_filter

    # 6. Persistence Enforcement: 90-day DECAYLINEAR to reduce churn
    # Smoothing window increased to lower turnover and improve Martin ratio consistency
    smoothed_alpha = DECAYLINEAR(raw_signal, 90)

    # 7. Non-linear amplification of signal dispersion
    # Retained power transform to help separate the top-ranked names from the pack
    final_alpha = SIGNEDPOWER(smoothed_alpha, 1.5)

    # 8. Final cross-sectional ranking
    # RANK ensures robustness and compatibility with the long-only portfolio constraint
    return RANK(final_alpha)