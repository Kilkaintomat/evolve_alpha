from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['value'].unstack('secid')

    # 1. Macro-Conditioning: Use tanh to smooth the USDRUB regime impact
    # This prevents binary flips and provides a nuanced directional multiplier
    usd_delta = (usdrub / usdrub.shift(20)) - 1.0
    macro_regime = np.tanh(usd_delta * 10.0)

    # 2. Multi-lookback Momentum: 21d and 126d blend 
    # Captures both immediate momentum and trend persistence
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_fast = DECAYLINEAR(res_ret / (TS_STD(res_ret, 21) + 1e-9), 21)
    trend_slow = DECAYLINEAR(res_ret / (TS_STD(res_ret, 126) + 1e-9), 126)
    momentum = 0.3 * trend_fast + 0.7 * trend_slow

    # 3. Microstructure: Normalized VWAP pressure and volatility-adjusted gap
    # Normalize gap by 20d volatility to highlight idiosyncratic shocks
    vwap_pressure = c / vwap.replace(0, 1e-9) - 1.0
    gap = (o / c.shift(1)) - 1.0
    gap_adj = gap / (TS_STD(ret, 20) + 1e-9)

    # 4. Adaptive Volatility Dampening
    # Use 60d window to better penalize current volatility spikes
    vol_dampener = 1.0 / (TS_STD(ret, 60) + 1e-9)

    # 5. Composite signal construction
    # Blending momentum, microstructure, and gaps multiplied by the macro regime
    raw_signal = (0.5 * momentum + 0.2 * vwap_pressure + 0.3 * gap_adj) * macro_regime
    
    # 6. Final signal construction: Ranking plus extended decay to reduce turnover
    # The 20-bar decay window helps smooth the signal and lower turnover
    return RANK(DECAYLINEAR(raw_signal * vol_dampener, 20))