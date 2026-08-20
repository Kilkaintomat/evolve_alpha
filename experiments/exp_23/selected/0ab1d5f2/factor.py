from __future__ import annotations
import pandas as pd
from helper import RANK, TS_CORR, REGBETA, DECAYLINEAR, SCALE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price and liquidity data extraction
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Capture intraday price pressure: relative deviation from VWAP
    # Institutional order flow often exhibits persistence relative to VWAP
    pressure = (close - vwap) / (close + 1e-9)

    # 2. Residualize returns against market to isolate idiosyncratic alpha
    # This forces the factor to capture stock-specific skill rather than beta
    beta = REGBETA(ret, mkt_ret, 252)
    residual_ret = ret - beta.shift(1) * mkt_ret

    # 3. Combine pressure with residual persistence, liquidity-scaled
    # Using turnover (volume/shares) ensures cross-sectional comparability
    raw_signal = TS_CORR(RANK(pressure), RANK(residual_ret), 30)
    
    # 4. Normalize by turnover to focus on assets with information diffusion friction
    # High turnover stocks often reflect faster, less persistent info cycles
    normalized_signal = raw_signal * SCALE(turnover)

    # 5. Apply long-term smoothing to reduce signal churn 
    # A 30-bar window acts as an inertia filter to ensure the rank signal is stable
    return DECAYLINEAR(normalized_signal, 30)