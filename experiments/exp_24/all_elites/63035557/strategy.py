from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Microstructure: Normalized overnight gap signal
    prev_c = c.shift(1)
    overnight_gap = ZSCORE(np.log((o / (prev_c + 1e-9)).clip(0.95, 1.05)))

    # 2. Path Quality: EWMA-smoothed daily range normalization (more robust than Parkinson)
    daily_range = (np.log(high / (low + 1e-9))).ewm(span=60, adjust=False).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (daily_range + 1e-9))

    # 3. Microstructure: VWAP-to-Close deviation
    vwap_deviation = RANK((vwap - c) / (c + 1e-9))

    # 4. Liquidity Filter: Linear rank-based scaling for cross-sectional diversity
    # Replaced exponential penalty to reduce cluster formation in ranking
    amihud = (ret.abs() / (val + 1e-6)).rolling(60).mean()
    liquidity_filter = 1.0 - (0.5 * RANK(amihud))

    # 5. Adaptive Regime Filter: Tanh-based market momentum scaler
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    mkt_mom = mkt_ret.rolling(20).mean()
    regime_mask = np.tanh(2.0 * mkt_mom / mkt_vol)

    # 6. Signal Synthesis: Balanced combination
    raw_signal = (0.2 * trend_consistency + 
                  0.3 * overnight_gap + 
                  0.2 * liquidity_filter + 
                  0.3 * vwap_deviation)

    # 7. Smoothing: Increased EMA window to 252 (one year) to curb turnover churn
    # This forces the signal to capture long-term structural persistence rather than noise
    smoothed_signal = EMA(raw_signal, 252) * regime_mask

    # 8. Risk Parity Scaling: Normalize by EWMA range to manage drawdown
    final_signal = smoothed_signal / (daily_range + 1e-9)

    # Final cross-sectional ranking
    return RANK(final_signal)