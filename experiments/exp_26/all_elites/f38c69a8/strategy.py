from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    
    # 1. Microstructure Signal: VWAP pressure (Close / VWAP - 1)
    # Captures intraday mean-reversion potential against volume-weighted benchmarks
    vwap_pressure = (close / (vwap + 1e-9)) - 1.0
    
    # 2. Risk-adjusted Return: Normalize volatility to stabilize signal across regimes
    # Using TS_STD over a 20d window to reduce sensitivity to noisy price spikes
    vol_adj = ret.rolling(20).std() + 1e-9
    adj_ret = ret / vol_adj
    
    # 3. Liquidity conditioning: normalize by 90-bar ADV to filter low participation noise
    # Extended window to 90 bars as per threshold_tuning insight to improve reliability
    adv90 = TS_MEAN(vol, 90)
    liq_norm = turnover / (adv90.rolling(60).mean() + 1e-6)
    
    # 4. Microstructure friction component: simple High-Low spread proxy
    # Captures compensation for illiquidity which is currently unexploited
    spread = np.log(high / low).rolling(20).mean()
    
    # 5. Signal Synthesis: Combine pressure, volatility-adjusted returns, and spread signal
    # Interaction creates a robust alpha mechanism addressing low recency performance
    raw_signal = (vwap_pressure * 0.5) + (adj_ret * 0.2) + (spread * 0.3)
    
    # 6. Apply decay to reduce signal churn as per turnover optimization insight
    # Increased DECAYLINEAR window to 45 to reduce turnover and trade costs
    decayed_signal = DECAYLINEAR(raw_signal * liq_norm, 45)
    
    # 7. Final Ranking: ZSCORE and RANK to ensure cross-sectional neutrality for B2 projection
    # Ensures factor compatibility with beta-neutral long-short book requirements
    return ZSCORE(RANK(decayed_signal))