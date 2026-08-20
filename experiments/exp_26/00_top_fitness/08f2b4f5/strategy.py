from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for daily cross-sectional calculation
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')

    # 1. Macro Regime Gate: Dampen activity when FX volatility is extreme
    fx_change = (usdrub / usdrub.shift(20)) - 1.0
    macro_gate = 1.0 / (1.0 + RANK(fx_change.abs().rolling(20).mean()))

    # 2. Momentum: Shortened window to 40 days to capture recent trends
    vol_adj_ret = ret / (TS_STD(ret, 40) + 1e-9)
    trend = DECAYLINEAR(vol_adj_ret, 40)

    # 3. Liquidity: Amihud shock (Amihud relative to 60-day mean)
    amihud = ret.abs() / (turnover + 1e-9)
    liq_shock = -(amihud / (TS_MEAN(amihud, 60) + 1e-9))

    # 4. Microstructure: Intraday pressure (VWAP divergence)
    pressure = -((close / (vwap + 1e-9)) - 1.0)

    # 5. Volatility: 20-day Parkinson for adaptive risk scaling
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(20).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson))

    # 6. Dynamic Blend: ZSCORE components to ensure balanced contribution
    # We utilize a dynamic weighting structure gated by macro and volatility
    raw_signal = (0.35 * ZSCORE(trend) + 0.35 * ZSCORE(liq_shock) + 0.3 * ZSCORE(pressure))
    raw_signal = raw_signal * vol_gate * macro_gate

    # 7. Final Smoothing/Ranking: 10-day EMA to balance noise and persistence
    return RANK(EMA(raw_signal, 10))