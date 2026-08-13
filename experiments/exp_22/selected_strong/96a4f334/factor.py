from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extracting primitives for analysis
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid').replace(0, 1e-9)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Conditioned Residual Momentum: Capture trends adjusted for market beta
    # Using a 126d window to match the decay horizon of MOEX liquidity
    beta = REGBETA(ret, mkt_ret, 126).shift(1)
    res_ret = ret - beta * mkt_ret
    # Capture trend intensity using EMAs for smoothing
    trend_signal = EMA(res_ret, 63) / (TS_STD(res_ret, 63) + 1e-9)
    # Modulate trend by USDRUB delta to account for currency-exposed risk premia
    usd_delta = (usdrub - usdrub.shift(63)) / usdrub.shift(63).rolling(63).std()
    trend_modulated = trend_signal * (1.0 + np.tanh(usd_delta))

    # 2. Overnight Microstructure: Capture overnight gap signal
    # This targets the morning rebalancing effect often seen in liquid MOEX stocks
    gap_signal = (o - c.shift(1)) / c.shift(1).replace(0, 1e-9)

    # 3. Liquidity/Microstructure Penalty: Corwin-Schultz spread
    # Penalizing friction-heavy names improves the quality of the long-only book
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = EMA(hl_ratio, 63)

    # 4. Composite Construction: Weighted combination
    # Weights reflect the contribution of momentum (0.5), gaps (0.3), and friction (0.2)
    raw_signal = (0.5 * RANK(trend_modulated) + 0.3 * RANK(gap_signal) - 0.2 * RANK(cs_spread))
    
    # Final return output as a ranked signal for cross-sectional stability
    return RANK(raw_signal)