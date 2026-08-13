from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for calculation
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Trend Momentum: 60-day decay-weighted vol-adjusted return
    # Captures persistent structural trends while normalizing by realized volatility
    vol_adj_ret = ret / (TS_STD(ret, 60) + 1e-9)
    trend = DECAYLINEAR(vol_adj_ret, 60)

    # 2. Amihud Liquidity Shock
    # Measures institutional cost of liquidity; spikes indicate stress and potential reversals
    amihud = ret.abs() / (turnover + 1e-9)
    liq_shock = -(amihud / (TS_MEAN(amihud, 60) + 1e-9))

    # 3. Microstructure: Intraday VWAP pressure
    # Identifies order-flow imbalances relative to the daily volume-weighted average price
    pressure = -((close / (vwap + 1e-9)) - 1.0)

    # 4. Volatility Gate: ZSCORE-based Abnormal Parkinson Volatility
    # Identifies stocks with idiosyncratic volatility spikes relative to their 20-day mean
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(20).mean().pow(0.5)
    vol_zscore = ZSCORE(parkinson)
    # Suppress signal for stocks with volatility significantly above the cross-sectional mean
    vol_gate = 1.0 / (1.0 + vol_zscore.clip(0, None))

    # 5. Dynamic Synthesis: ZSCORE components to prioritize information content
    # Standardizing components ensures stable impact and prevents scale-dominance
    raw_signal = (0.3 * ZSCORE(trend) + 0.4 * ZSCORE(liq_shock) + 0.3 * ZSCORE(pressure)) * vol_gate

    # 6. Smoothing: Reduced window to 5-day EMA for faster signal reaction
    # Balances responsiveness against the turnover penalty by reducing signal lag
    smoothed_signal = EMA(raw_signal, 5)

    return RANK(smoothed_signal)