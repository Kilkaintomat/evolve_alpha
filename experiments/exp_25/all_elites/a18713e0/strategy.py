from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_CORR, SHIFT, SIGNEDPOWER, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = SHIFT(c, 1)
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Intraday Pressure: Standardized price divergence relative to VWAP
    # Captured as mean-reversion pressure against VWAP
    intraday_pressure = (c - vwap) / (c + 1e-9)

    # 2. Volatility-Adjusted Overnight Gap: Captures liquidity shifts
    # Scaled by local volatility to focus on abnormal overnight information
    raw_gap = (o / (c_prev + 1e-9)) - 1.0
    gap = raw_gap / (TS_STD(raw_gap, 20) + 1e-9)
    
    # 3. Liquidity Risk Filter: Inverse Amihud score
    # Using a 60-day window to align with universe-wide liquidity regimes
    amihud = (ret.abs() / (val + 1e-9)).rolling(60).mean()
    liquidity_score = 1.0 / (amihud + 1e-9)

    # 4. Macro-regime conditioning: Interaction with USDRUB
    # Captures correlation between returns and currency risk
    macro_tilt = TS_CORR(ret, usdrub, 60)

    # 5. Integrated Signal Construction
    # Combined components aggregated multiplicatively to highlight high-conviction events
    ret_vol_corr = TS_CORR(ret, v, 20)
    raw_signal = (intraday_pressure + gap) * ret_vol_corr * liquidity_score * macro_tilt

    # 6. Persistence Enforcement: Increased window to 120-day DECAYLINEAR
    # Reduces turnover by prioritizing historical persistence over high-frequency noise
    smoothed_alpha = DECAYLINEAR(raw_signal, 120)

    # 7. Non-linear dispersion
    # SIGNEDPOWER(1.5) provides a balance between extreme outlier sensitivity and distribution spread
    final_alpha = SIGNEDPOWER(smoothed_alpha, 1.5)

    # 8. Final cross-sectional ranking
    return RANK(final_alpha)