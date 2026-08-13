from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core price and volume data for cross-sectional processing
    # Using unstack preserves the multiindex structure needed for ranking
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Trend Momentum: Extended 180-day DECAYLINEAR for structural persistence
    # Longer memory reduces churn and improves signal stability in institutional regimes
    vol_conviction = vol / (TS_MEAN(vol, 60) + 1e-9)
    trend = DECAYLINEAR(ret * vol_conviction, 180)

    # 2. Overnight vs Intraday Gap: Scaled for more aggressive capture
    # Captures institutional overnight drift independent of daily trends
    overnight_gap = (open_p / close.shift(1)) - 1.0
    
    # 3. Microstructure Flow: Price-Volume Correlation
    # Uses 60-day rolling correlation to identify regimes of high-conviction flow
    flow_conviction = CORR(ret, vol, 60)

    # 4. Volatility Gate: Softened exponent (square root) for steadier dampening
    # Prevents overly aggressive exclusion during neutral volatility regimes
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + parkinson.pow(0.5))

    # 5. Microstructure Filter: Close-to-VWAP divergence
    # Provides counter-trend mean reversion to hedge against momentum extremes
    micro_reversion = (close / (vwap + 1e-9)) - 1.0

    # 6. Signal Synthesis: Combine components with optimized weights
    # Reduced reliance on the noisy short-term gap, prioritizing trend and flow stability
    raw_signal = (0.5 * ZSCORE(trend) + 0.2 * ZSCORE(flow_conviction) - 0.3 * ZSCORE(micro_reversion) + 0.1 * ZSCORE(overnight_gap)) * vol_gate

    # 7. Final Rank output ensures a distribution suitable for beta-neutral book construction
    # RANK is used directly to define the long/short execution threshold
    return RANK(raw_signal)