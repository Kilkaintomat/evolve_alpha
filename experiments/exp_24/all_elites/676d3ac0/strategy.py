from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD, TS_MEAN, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack inputs for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    val = panel['value'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Idiosyncratic Alpha: Market-neutralize via 60-day beta regression
    beta = REGBETA(ret, mkt_ret, 60)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Microstructure: Normalized overnight gap signal, focused on idiosyncratic drift
    overnight_gap = ZSCORE(np.log((o / (c_prev + 1e-9)).clip(0.95, 1.05)))

    # 3. Liquidity: Amihud measure to capture information-to-impact cost ratios
    amihud = (res_ret.abs() / (val + 1e-9)).rolling(20).median()
    liquidity_pressure = 1.0 - RANK(amihud)

    # 4. Regime Filter: EMA-based volatility normalization to adapt to changing regimes
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(2.0 * mkt_ret.ewm(span=60, adjust=False).mean() / mkt_vol)

    # 5. Signal Synthesis: Combine components with 90-day decay for faster reaction
    # Faster decay helps reduce signal lag and turnover penalty
    raw_signal = (0.4 * DECAYLINEAR(res_ret, 90) + 
                  0.3 * DECAYLINEAR(overnight_gap, 90) + 
                  0.3 * liquidity_pressure) * regime_mask
    
    # 6. Risk Adjustment: Final normalization by 20-day volatility to suppress tail-risk
    final_signal = raw_signal / (TS_STD(res_ret, 20) + 1e-9)
    
    # Rank across the cross-section for long-only book participation
    return RANK(final_signal)