from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, SCALE, EMA, DECAYLINEAR, TS_MEAN, TS_STD, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core primitives
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid').mean(axis=1)

    # 1. Macro Regime Gate: Adaptive scaling based on FX and Oil volatility
    fx_vol = (usdrub / usdrub.shift(20) - 1.0).abs().rolling(20).mean()
    bnt_vol = (brent / brent.shift(20) - 1.0).abs().rolling(20).mean()
    macro_gate = 1.0 / (1.0 + RANK(fx_vol + bnt_vol)) # Dampen during instability

    # 2. Microstructure: Decompose overnight vs intraday performance
    overnight = np.log(open_p / close.shift(1).clip(1e-9, None))
    intraday = np.log(close / open_p.clip(1e-9, None))

    # 3. Enhanced Trend Momentum: Faster 20-day decay to improve recency
    rel_vol = vol / (TS_MEAN(vol, 60) + 1e-9)
    vol_adj_ret = ret / (TS_STD(ret, 20) + 1e-9)
    trend = DECAYLINEAR(vol_adj_ret * rel_vol, 20) # Faster decay

    # 4. Short-term Reversal: 5-day return inverse to correct static signal bias
    reversal = -1.0 * (ret.rolling(5).sum())

    # 5. Volatility Scaling: Parkinson range gate
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(20).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson))

    # 6. Synthesis: Blended Alpha with SCALE to ensure equal contribution
    # ZSCORE followed by SCALE forces each component to have uniform impact
    raw_signal = (SCALE(ZSCORE(trend)) + SCALE(ZSCORE(overnight)) - SCALE(ZSCORE(intraday)) + SCALE(ZSCORE(reversal))) * vol_gate * macro_gate

    # 7. Smoothing: Final EMA to minimize noise while maintaining signal speed
    return RANK(EMA(raw_signal, 3))