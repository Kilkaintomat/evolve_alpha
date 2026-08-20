from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_SUM

def get_parkinson_vol(high, low, window=252):
    # Calculate range-based volatility over a 252-day regime window for stable risk gating
    log_range = (np.log(high) - np.log(low)) ** 2
    return np.sqrt(TS_SUM(log_range, window) / (4.0 * np.log(2.0) * window)) + 1e-9

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for cross-sectional processing
    ret = panel['ret'].unstack('secid')
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Institutional Trend: 252-day decay stabilizes momentum with volume conviction
    # Using volume-weighted returns improves signal quality in liquid names
    weighted_ret = ret * vol
    trend = DECAYLINEAR(weighted_ret, 252) / (DECAYLINEAR(vol, 252) + 1e-9)

    # 2. Microstructure Pressure: Close-to-VWAP divergence (60d decay)
    # Captures intraday mean reversion while filtering noise with longer decay
    pressure = DECAYLINEAR((close / (vwap + 1e-9)) - 1.0, 60)

    # 3. Dynamic Liquidity Normalization: Scales by turnover ratio to favor institutional depth
    liq_regime = turnover / (DECAYLINEAR(turnover, 252) + 1e-9)

    # 4. Parkinson Risk Gate: Normalizes volatility context to prevent signal dilution during regimes
    asset_risk = get_parkinson_vol(h, l, 252)
    risk_gate = 1.0 / (1.0 + RANK(asset_risk))

    # 5. Signal Synthesis: Combine trend and reversion components with risk/liquidity scaling
    # ZSCORE ensures robust cross-sectional mixing before final ranking
    raw_signal = (0.6 * ZSCORE(trend) - 0.4 * ZSCORE(pressure)) * risk_gate * liq_regime

    # 6. Final Ranking: Enforces uniformity for beta-neutral projection
    # Ensures that the cross-section is centered, facilitating the orthogonal projection B2
    return RANK(raw_signal)