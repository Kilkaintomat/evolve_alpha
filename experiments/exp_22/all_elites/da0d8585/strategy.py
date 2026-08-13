from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, SHIFT, RANK, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional processing
    adj_c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0, 1e-6)
    vol = panel['volume'].unstack('secid').replace(0, 1e-6)
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. 60-day liquidity-weighted momentum: captures persistent trend while penalizing illiquidity
    mom = (adj_c - SHIFT(adj_c, 60)) / val

    # 2. Parkinson volatility: captures intraday range as risk proxy for lottery-stock avoidance
    parkinson_vol = np.log(h / l)**2

    # 3. Relative turnover anomaly: captures sudden surges in trading activity
    norm_vol = np.log1p(vol) / EMA(np.log1p(vol), 60)

    # 4. Overnight Gap: captures microstructure price discovery independent of intraday trend
    gap = (o / SHIFT(c, 1)) - 1.0

    # 5. Composite signal: Combine momentum, volume, and gap with non-linear volatility penalty
    # SIGNEDPOWER(vol, 0.5) applies non-linear weighting to tail-risk stocks
    raw_signal = RANK(mom) + RANK(norm_vol) + RANK(gap) - SIGNEDPOWER(RANK(parkinson_vol), 0.5)

    # 6. Smoothing: Reduced window from 60 to 10 for responsiveness
    # This balances turnover reduction with information freshness
    final_factor = EMA(raw_signal, 10)

    return final_factor