from __future__ import annotations
import pandas as pd
from helper import TS_STD, DECAYLINEAR, RANK, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure component: Overnight gap using adjusted price logic
    # Use O/C_prev to capture jump-risk while avoiding split discontinuities
    gap = (panel['open'].unstack('secid') / c.shift(1)) - 1

    # 2. Relative Volume: Identify high-conviction moves
    # Normalize by 60d median turnover to filter noise
    med_v = v.rolling(60).median()
    rel_v = v / (med_v + 1e-6)

    # 3. Flow Pressure: Intraday price deviation from Parkinson range
    # Parkinson range volatility captures microstructure risk
    parkinson = (h / (l + 1e-6))**2
    flow_pressure = (c / panel['vwap'].unstack('secid') - 1) / (parkinson.rolling(20).mean() + 1e-6)

    # 4. Integrate components with volume weighting
    # Combine gap and pressure, scaled by relative volume
    raw_signal = (flow_pressure - gap) * rel_v

    # 5. Apply 40-day decay for persistence and responsiveness
    # Shorter window reduces autocorrelation and improves signal adaptability
    smoothed = DECAYLINEAR(raw_signal, 40)

    # 6. Beta-neutralization using a responsive 60-day window
    # Improves idiosyncratic alpha isolation in fast-changing regimes
    beta = REGBETA(smoothed, mkt, 60)
    alpha = smoothed - beta.shift(1) * mkt

    # 7. Volatility-scaling for risk-parity
    vol_scale = TS_STD(ret, 60)
    scaled_alpha = alpha / (vol_scale + 1e-6)

    # 8. Cross-sectional ranking for long-only book
    return RANK(scaled_alpha)