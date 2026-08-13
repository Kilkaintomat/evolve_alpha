from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_MEAN, TS_STD, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for cross-sectional calculation
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Decomposition: Overnight vs Intraday
    overnight = np.log(open_p / close.shift(1).clip(1e-9, None))
    intraday = np.log(close / open_p.clip(1e-9, None))
    
    # 2. Trend Momentum: 20-day decay-weighted vol-adjusted return
    vol_adj_ret = ret / (TS_STD(ret, 20) + 1e-9)
    trend = DECAYLINEAR(vol_adj_ret, 20)

    # 3. Volume-Conditioned Reversal: Interaction using continuous relative volume
    # Replace binary threshold with ZSCORE(rel_vol) to capture continuous exhaustion
    rel_vol = vol / (TS_MEAN(vol, 20) + 1e-9)
    reversal = -intraday * ZSCORE(rel_vol)

    # 4. Parkinson-Vol Scale for idiosyncratic risk dampening
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson))

    # 5. Liquidity: Amihud shock
    amihud = ret.abs() / (turnover + 1e-9)
    liq_shock = -(amihud / (TS_MEAN(amihud, 60) + 1e-9))
    
    # 6. Macro Filter: USDRUB 60-day trend scaling to reduce style correlation
    fx_trend = (usdrub / usdrub.shift(60)) - 1.0
    macro_mod = 1.0 - RANK(fx_trend.abs())

    # 7. Synthesis: Blended Alpha with macro modulation
    # Weights updated to include macro_mod and stabilize the reversal signal
    raw_signal = (0.25 * ZSCORE(trend) + 0.25 * ZSCORE(reversal) + 0.2 * ZSCORE(overnight) + 0.3 * ZSCORE(liq_shock)) * vol_gate * macro_mod

    # 8. Smoothing: Increased to 20-day EMA to reduce turnover and transaction costs
    # Using RANK to ensure robust cross-sectional ordering for the beta-neutral book
    return RANK(EMA(raw_signal, 20))