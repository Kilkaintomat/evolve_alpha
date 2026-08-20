from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for daily processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close_prev = close.shift(1)
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Structural Momentum: 120-day DECAYLINEAR to improve persistence and reduce churn
    # Extended window reduces turnover impact while capturing structural trends
    vol_norm = vol / (TS_MEAN(vol, 60) + 1e-9)
    trend = DECAYLINEAR(ret * vol_norm, 120)

    # 2. Decomposition: Capture overnight vs intraday information diffusion
    # Overnight gap captures information asymmetry that occurs outside main trading hours
    overnight_gap = (open_p / close_prev) - 1.0
    gap_signal = ZSCORE(overnight_gap)

    # 3. Microstructure: Normalized Close-to-VWAP divergence
    # Measures cost-efficiency; standardized to ensure it competes fairly with trend
    micro_reversion = (close / (vwap + 1e-9)) - 1.0

    # 4. Volatility Dampening: Parkinson range Z-score gating
    # Replaces heuristic power with cross-sectional Z-score to normalize idiosyncratic risk
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + ZSCORE(parkinson))

    # 5. Signal Synthesis: Combined momentum (0.5), overnight (0.3), and mean reversion (-0.2)
    # The synthesis is dampening by the vol_gate to prioritize stable names
    raw_signal = (0.5 * ZSCORE(trend) + 0.3 * gap_signal - 0.2 * ZSCORE(micro_reversion)) * vol_gate

    # Return cross-sectional ranking for stable beta-neutral book construction
    return RANK(raw_signal)