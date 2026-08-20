from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for daily cross-sectional calculation
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Macro-Regime Gate: Estimate volatility of global macro indicators
    # Dampen signaling during periods of high currency/commodity instability
    fx_vol = TS_STD(usdrub.pct_change(), 20)
    oil_vol = TS_STD(brent.pct_change(), 20)
    macro_gate = 1.0 / (1.0 + RANK(fx_vol + oil_vol))

    # 2. Microstructure: Decompose overnight gap vs intraday drift
    overnight = np.log(open_p / close.shift(1).clip(1e-9, None))
    intraday = np.log(close / open_p.clip(1e-9, None))
    
    # 3. Trend Momentum: 40-day decay window, volume-adjusted
    # Reduced window and volume conviction to improve responsiveness
    vol_adj_ret = ret / (TS_STD(ret, 20) + 1e-9)
    vol_conviction = EMA(vol / (TS_MEAN(vol, 60) + 1e-9), 5)
    trend = DECAYLINEAR(vol_adj_ret * vol_conviction, 40)

    # 4. Liquidity Gate: Amihud shock transformation
    amihud = ret.abs() / (vol + 1e-9)
    norm_amihud = amihud / (TS_MEAN(amihud, 60) + 1e-9)
    liquidity_gate = 1.0 / (1.0 + RANK(norm_amihud))

    # 5. Volatility Scaling: Parkinson range proxy
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(20).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson))

    # 6. Synthesis: Balanced weighting includes macro-gate for regime stability
    raw_signal = (0.4 * ZSCORE(trend) + 0.3 * ZSCORE(overnight) - 0.3 * ZSCORE(intraday)) * liquidity_gate * vol_gate * macro_gate

    # 7. Smoothing: Reduced EMA window to 8 days to improve recency performance
    return RANK(EMA(raw_signal, 8))