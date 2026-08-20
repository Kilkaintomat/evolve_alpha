from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data into wide form (begin x secid)
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Idiosyncratic residual return
    # Using 250-bar beta for stable residual estimation
    beta = REGBETA(ret, mkt, 250)
    resi_ret = ret - beta.shift(1) * mkt

    # 2. Volume-weighted pressure/liquidity filter
    # Close relative to VWAP indicates execution exhaustion
    pressure = (c / v.replace(0, 1e-9)) - 1

    # 3. Volatility filter: Parkinson range (High/Low)
    # Normalizing by 60-bar Parkinson range dampens signals in noisy regimes
    parkinson_vol = (h / l.replace(0, 1e-9)).rolling(60).mean()

    # 4. Composite idiosyncratic signal
    # Combining residual return with volume pressure, filtering by volatility
    # This targets idiosyncratic moves that align with liquidity exhaustion
    raw_signal = (resi_ret - 0.5 * pressure) / (parkinson_vol.replace(0, 1e-9) + 1e-9)

    # 5. Temporal Smoothing: DECAYLINEAR(120) for turnover reduction
    # Extended window to 120 bars to curb high signal churn
    smoothed_signal = DECAYLINEAR(raw_signal, 120)

    # 6. Final Ranking: ZSCORE for cross-sectional ordinal targets
    return ZSCORE(smoothed_signal)