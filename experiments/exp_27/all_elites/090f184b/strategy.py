from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack necessary primitives for factor calculation
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Conditioned Flow Proxy
    # We capture return-volume correlation over 15 bars to increase responsiveness
    # We condition this by the recent 15-bar trend of USDRUB to capture macro regime shifts
    flow_delta = CORR(ret, vol, 15)
    macro_trend = (usdrub / usdrub.shift(15) - 1)
    flow_proxy = flow_delta * np.sign(macro_trend)

    # 2. VWAP Pressure as a liquidity exhaustion proxy
    # Measures divergence between close and vwap, normalized by 15-bar volatility
    # High divergence suggests liquidity pressure or institutional flow imbalances
    vwap_div = (close / vwap) - 1
    vol_15 = (ret.rolling(15).std() + 1e-9)
    vwap_pressure = vwap_div / vol_15

    # 3. Composite Signal: Combine macro-flow and VWAP pressure
    # Multiplicative interaction targets liquidity-driven price anomalies
    raw_signal = flow_proxy * vwap_pressure

    # 4. Temporal Smoothing: Apply 15-bar DECAYLINEAR
    # Faster decay window (15) improves responsiveness and lowers the IC decay horizon,
    # which helps in reducing the turnover penalty compared to 60-bar EMA models.
    smoothed = DECAYLINEAR(raw_signal, 15)

    # 5. Final cross-sectional ranking
    # Centering and scaling ensures optimal beta-neutral projection in the simulator
    return ZSCORE(RANK(smoothed))