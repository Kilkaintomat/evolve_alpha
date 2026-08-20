from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, SHIFT, RANK, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional processing
    adj_c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0, 1e-6)
    vol = panel['volume'].unstack('secid').replace(0, 1e-6)

    # 1. Momentum: 60-day price change, liquidity-adjusted to emphasize tradable liquid names
    mom = (adj_c - SHIFT(adj_c, 60)) / val

    # 2. Liquidity Anomaly: Volume relative to its 60-day trend to capture demand shocks
    vol_anomaly = np.log1p(vol) / EMA(np.log1p(vol), 60)

    # 3. Risk Filter: Parkinson Volatility to penalize lottery-style stocks with high intraday range
    parkinson_vol = np.log(h / l)**2

    # 4. Overnight Gap: Sentiment signal independent of 60-day trend
    gap = (o / SHIFT(c, 1)) - 1.0

    # 5. Interaction Component: Multiply momentum by vol-anomaly to isolate high-conviction trends
    # RANK is used before interaction to ensure the product is bounded and stable cross-sectionally
    interaction = RANK(mom) * RANK(vol_anomaly)

    # 6. Composite signal: Combine intersection with gap and subtract risk-penalty
    # Reduced smoothing window to 20 to improve responsiveness and decay horizon
    raw_signal = interaction + RANK(gap) - RANK(parkinson_vol)
    
    return EMA(raw_signal, 20)