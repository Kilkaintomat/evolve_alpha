from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, CORR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack necessary primitives for factor calculation
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Price-Volume interplay: Capture volume-price divergence
    # Using a 40-bar window to identify persistent flow-driven trends without daily noise
    flow_proxy = CORR(ret, vol, 40)

    # 2. VWAP Pressure: Price relative to VWAP indicates execution demand
    # Divergence between close price and VWAP serves as a proxy for intraday accumulation
    vwap_pressure = (close / vwap) - 1

    # 3. Composite signal: Multiplicative interaction of flow and pressure
    # We prioritize states where volume and price movement are directionally aligned
    raw_signal = flow_proxy * vwap_pressure

    # 4. Temporal Smoothing: Apply decay to manage turnover and improve stability
    # The 20-bar decay window balances responsiveness with turnover constraints
    # as suggested by the low decay horizon observed in previous variants.
    smoothed = DECAYLINEAR(raw_signal, 20)

    # 5. Cross-sectional Ranking:
    # Normalizing the output ensures it fits the long-short projection space requirement.
    return RANK(smoothed)