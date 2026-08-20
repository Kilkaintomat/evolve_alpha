from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core primitives for cross-sectional processing
    close = panel['close'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    value = panel['value'].unstack('secid')

    # 1. Institutional Momentum: Leveraging 120-day decay with volume conviction
    # Using volume-weighted returns improves signal quality in liquid names
    vol_conviction = EMA(vol / (TS_MEAN(vol, 60) + 1e-9), 5)
    trend = DECAYLINEAR(ret * vol_conviction, 120)

    # 2. Liquidity-Adjusted Filtering: Amihud-based turnover gating
    # Dampens signal in assets with high microstructure friction (low volume/high return impact)
    amihud = (ret.abs() / (value + 1e-9))
    liq_gate = 1.0 / (1.0 + RANK(amihud).pow(0.5))

    # 3. Parkinson Range Risk Gate: Range-based volatility gating
    # Penalizes assets with erratic high-low price swings to ensure signal quality
    parkinson = (np.log(high) - np.log(low)).pow(2)
    risk_gate = 1.0 / (1.0 + RANK(EMA(parkinson, 60)).pow(0.5))

    # 4. Signal Synthesis: Combine momentum with liquidity and risk anchors
    # Multiplicative structure ensures that liquidity and risk gates act as filters
    raw_signal = ZSCORE(trend) * liq_gate * risk_gate

    # 5. Persistence Filtering: Applying 20-day decay to reduce turnover cost
    # DECAYLINEAR(20) provides a more stable rank transition than raw daily signals
    return RANK(DECAYLINEAR(raw_signal, 20))