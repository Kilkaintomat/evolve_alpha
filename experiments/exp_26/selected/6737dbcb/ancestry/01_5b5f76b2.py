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
    
    # 1. Microstructure Signal: VWAP pressure (Close / VWAP - 1)
    # Captures intraday mean-reversion potential against volume-weighted benchmarks
    vwap_pressure = (close / (vwap + 1e-9)) - 1.0
    
    # 2. Risk-adjusted Return: Normalize volatility to stabilize signal across regimes
    # Using TS_STD over a 20d window to reduce sensitivity to noisy price spikes
    vol_adj = ret.rolling(20).std() + 1e-9
    adj_ret = ret / vol_adj
    
    # 3. Liquidity conditioning: normalize by average turnover to filter low participation noise
    # Using 20-bar mean to keep the signal structural rather than instantaneous
    adv20 = TS_MEAN(vol, 20)
    liq_norm = turnover / (adv20.rolling(60).mean() + 1e-6)
    
    # 4. Signal Synthesis: Combine pressure and volatility-adjusted returns
    # The interaction of these two signals creates a more robust alpha mechanism
    raw_signal = (vwap_pressure * 0.7) + (adj_ret * 0.3)
    
    # 5. Apply decay to reduce signal churn as per turnover optimization insight
    # DECAYLINEAR(15) provides a balance between persistence and responsiveness
    decayed_signal = DECAYLINEAR(raw_signal * liq_norm, 15)
    
    # 6. Final Ranking: ZSCORE and RANK to ensure cross-sectional neutrality for B2 projection
    # This ensures the factor is well-behaved for a beta-neutral long-short book
    return ZSCORE(RANK(decayed_signal))