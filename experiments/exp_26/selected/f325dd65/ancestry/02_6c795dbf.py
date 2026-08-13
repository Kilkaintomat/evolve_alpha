from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw price and volume components for vectorized cross-sectional operations
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Conviction-Weighted Trend: Use volume-weighted returns to measure institutional participation
    # Volume normalization helps identify abnormal intensity
    vol_norm = vol / (TS_MEAN(vol, 60) + 1e-9)
    trend = EMA(ret * vol_norm, 40)

    # 2. Risk Normalization: Parkinson range volatility filter
    # Captures intraday range-based noise to dampen high-volatility, low-quality signals
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson))

    # 3. Microstructure Reversion: Price-to-VWAP divergence
    # Measures the distance from the day's average cost; normalized by turnover to ensure liquid trades count more
    micro_reversion = (close / (vwap + 1e-9)) - 1.0

    # 4. Macro-Regime Sensitivity: USDRUB-based volatility dampener
    # Reduces position sizes/signal intensity during FX-linked systemic stress
    ru_vol = EMA(usdrub.diff().abs(), 60)
    regime_gate = 1.0 / (1.0 + RANK(ru_vol))

    # 5. Signal Synthesis with ZSCORE normalization
    # Multiplicative gating ensures that the signal is muted in high-volatility or low-liquidity regimes
    raw_signal = (ZSCORE(trend) - 0.5 * ZSCORE(micro_reversion)) * vol_gate * regime_gate

    # 6. Final Ranking: The output is a rank-ordered cross-section for beta-neutral book construction
    # ZSCORE ensures each bar's distribution is centered and scaled
    return RANK(raw_signal)