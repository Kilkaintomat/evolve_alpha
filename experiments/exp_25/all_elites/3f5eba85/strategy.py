from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, CORR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack data for microstructure and macro-conditioning
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Macro-condition: USDRUB trend sign to adapt to FX-linked volatility regimes
    fx_trend = EMA(usdrub, 20) - EMA(usdrub, 60)
    fx_sign = np.sign(fx_trend)

    # 2. Short-term drift & gap exhaustion
    # Use 5d return to capture short-term momentum
    momentum_5d = ret.rolling(5).sum()
    vol = np.log((h / (l + 1e-9)) + 1e-9) / (4 * np.log(2))
    gap = (o / c.shift(1)) - 1.0
    gap_signal = gap / (vol + 1e-4)

    # 3. Liquidity-adjusted VWAP pressure
    adv60 = TS_MEAN(v, 60)
    abn_vol = v / (adv60 + 1e-9)
    vwap_pressure = (c / (vwap + 1e-9)) - 1.0

    # 4. Integrated signal: Reversal logic + Momentum + Macro-tilt
    # Reversal components (gap/pressure) combined with drift
    raw_signal = (-(gap_signal) - (vwap_pressure * abn_vol)) + (momentum_5d * 0.5)
    
    # 5. Apply macro-conditioning
    conditioned_signal = raw_signal * fx_sign

    # 6. Smoothed ranking to stabilize turnover
    # Use 40d EMA to balance sensitivity and persistent alpha
    final_factor = EMA(conditioned_signal, 40)

    return RANK(final_factor)