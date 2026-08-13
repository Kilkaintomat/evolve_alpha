from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_MEAN, TS_STD, DECAYLINEAR, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for calculation
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Intraday vs Overnight decomposition
    # Capture different behavioral responses to news (overnight) vs session-long trend (intraday)
    overnight = np.log(open_p / close.shift(1).clip(1e-9, None))
    intraday = np.log(close / open_p.clip(1e-9, None))
    
    # 2. Trend Momentum: 20-day decay-weighted vol-adjusted return
    vol_adj_ret = ret / (TS_STD(ret, 20) + 1e-9)
    trend = DECAYLINEAR(vol_adj_ret, 20)

    # 3. Microstructure: Volume-Price interaction for alpha diversification
    pv_interplay = TS_CORR(ret, vol, 20)

    # 4. Volatility Gate: Parkinson range to dynamically dampen regime-driven noise
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson))

    # 5. Liquidity: Amihud shock for short-leg protection
    amihud = ret.abs() / (turnover + 1e-9)
    liq_shock = -(amihud / (TS_MEAN(amihud, 60) + 1e-9))

    # 6. Synthesis: Blended Alpha with additive tilt
    # Increased focus on reversal-like components to improve RankICIR
    raw_signal = (0.2 * ZSCORE(trend) + 0.15 * ZSCORE(overnight) - 0.15 * ZSCORE(intraday) + 0.2 * ZSCORE(pv_interplay) + 0.3 * ZSCORE(liq_shock)) * vol_gate

    # 7. Smoothing: EMA(10) to balance turnover penalty with speed of signal detection
    # Shortened window from 20 to 10 to capture fast-moving microstructure alpha
    return RANK(EMA(raw_signal, 10))