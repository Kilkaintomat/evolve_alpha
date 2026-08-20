from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_MEAN, TS_STD, DECAYLINEAR, RANK, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price and flow data
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-regime trend adjustment: USDRUB 60-bar trend
    # Sign the factor by the directional move of the currency to capture risk-off/on regimes
    macro_trend = (usdrub / usdrub.shift(60)) - 1

    # 2. Amihud liquidity measure: Illiquidity proxy to filter for high-quality flow
    # High absolute return-to-volume indicates price impact; inverse dampens low-conviction signals
    amihud = (ret.abs() / (val + 1e-12))
    avg_amihud = TS_MEAN(amihud, 60)

    # 3. Microstructure inefficiency: VWAP deviation
    # Captures institutional accumulation or distribution pressure
    vwap_spread = (vw - c) / (c + 1e-12)

    # 4. Integrate liquidity and macro-trend into a smoothed signal
    # Smoothing over 60 bars (DECAYLINEAR) preserves alpha decay while reducing turnover
    raw_signal = (vwap_spread / (avg_amihud + 1e-12)) * macro_trend
    smoothed_signal = DECAYLINEAR(raw_signal, 60)

    # 5. Volatility-scaling for risk-adjusted ranking
    # Standardizing by rolling volatility improves stability in turbulent regimes
    vol_scale = TS_STD(ret, 60)
    final_signal = smoothed_signal / (vol_scale + 1e-8)

    # 6. Cross-sectional ranking ensures distribution consistency
    # RANK() creates a robust long-only signal distribution
    return RANK(final_signal)