from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD, CORR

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

    # 1. Macro Regime Gate: Adaptive scaling based on FX and Oil trend volatility
    fx_vol = (usdrub / usdrub.shift(60) - 1.0).abs().rolling(60).mean()
    bnt_vol = (brent / brent.shift(60) - 1.0).abs().rolling(60).mean()
    macro_gate = 1.0 / (1.0 + RANK(fx_vol + bnt_vol))

    # 2. Microstructure: Decompose overnight vs intraday performance
    overnight = np.log(open_p / close.shift(1).clip(1e-9, None))
    intraday = np.log(close / open_p.clip(1e-9, None))

    # 3. Enhanced Trend Momentum: 40-day decay-weighted vol-adjusted return
    # Incorporate relative volume conviction to prioritize high-conviction momentum
    rel_vol = vol / (TS_MEAN(vol, 60) + 1e-9)
    vol_adj_ret = ret / (TS_STD(ret, 20) + 1e-9)
    trend = DECAYLINEAR(vol_adj_ret * rel_vol, 40)

    # 4. Mechanism Expansion: Liquidity-Beta sensitivity
    # Capture sensitivity of individual asset turnover to market-wide shocks
    liq_beta = CORR(rel_vol, mkt.reindex_like(rel_vol), 60)
    
    # 5. Volatility Scaling: Parkinson range gate for regime filtering
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson))

    # 6. Synthesis: Blended Alpha
    # ZSCORE keeps components comparable; macro_gate reduces exposure in volatile macro periods
    # Liquidity-beta acts as a risk premium tilt
    raw_signal = (0.35 * ZSCORE(trend) + 0.25 * ZSCORE(overnight) - 0.25 * ZSCORE(intraday) + 0.15 * ZSCORE(liq_beta)) * vol_gate * macro_gate

    # 7. Smoothing: 5-day EMA for faster response, reducing signal lag
    return RANK(EMA(raw_signal, 5))