from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core price and volume data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Improved Trend Momentum: Increased smoothing to reduce churn and capture institutional conviction
    vol_conviction = vol / (TS_MEAN(vol, 60) + 1e-9)
    trend = DECAYLINEAR(ret * vol_conviction, 120)

    # 2. Overnight vs Intraday Gap: Decomposing momentum to capture overnight premiums
    overnight_gap = (open_p / close.shift(1)) - 1.0
    
    # 3. Non-linear Volatility Gate: Parkinson range squared to sharpen risk penalty
    # Squaring the gate makes it more aggressive against high-vol names that usually hurt Martin recency
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + parkinson.pow(2))

    # 4. Microstructure Filter: Close-to-VWAP divergence proxy
    # Increased weight on the reversion signal to balance momentum tail-risks
    micro_reversion = (close / (vwap + 1e-9)) - 1.0

    # 5. Signal Synthesis: Combine components with adjusted weights
    # Trend (0.6), Reversion (0.4), and Overnight Component (0.2)
    # The multiplicative structure ensures dampening in high volatility regimes
    raw_signal = (0.6 * ZSCORE(trend) - 0.4 * ZSCORE(micro_reversion) + 0.2 * ZSCORE(overnight_gap)) * vol_gate

    # 6. Final Rank output for beta-neutral book stability
    return RANK(raw_signal)