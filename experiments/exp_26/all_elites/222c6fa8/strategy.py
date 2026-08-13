from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN, TS_SUM, LOG

def get_parkinson_vol(h, l, window=60):
    # Calculate Parkinson volatility to capture range-based risk without intraday data needs
    log_range = (np.log(h + 1e-9) - np.log(l + 1e-9)) ** 2
    # Use square root of variance of price range for risk sensitivity
    return np.sqrt(TS_SUM(log_range, window) / (4.0 * np.log(2.0) * window)) + 1e-9

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core primitives from the panel
    close = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Microstructure Signal: VWAP pressure
    # Measures intraday mean-reversion potential relative to volume-weighted benchmarks
    vwap_pressure = (close / (vwap + 1e-9)) - 1.0
    
    # 2. Volatility Adjustment
    # Normalize returns by 20d rolling standard deviation to equalize signal across regimes
    vol_adj_ret = ret / (ret.rolling(20).std() + 1e-9)
    
    # 3. Non-linear Liquidity Conditioning
    # Use LOG transformation to dampen the impact of liquidity outliers
    adv120 = TS_MEAN(vol, 120)
    liq_norm = LOG(1.0 + turnover / (adv120 + 1e-6))
    
    # 4. Tail Risk Filter
    # Use Parkinson volatility to penalize stocks with erratic price ranges
    p_vol = get_parkinson_vol(h, l, 60)
    risk_penalty = 1.0 / (1.0 + ZSCORE(p_vol))
    
    # 5. Signal Synthesis
    # Combine pressure and volatility-adjusted returns scaled by liquidity and risk-penalty
    raw_signal = (vwap_pressure * 0.5 + vol_adj_ret * 0.5) * liq_norm * risk_penalty
    
    # 6. Smoothing with extended decay
    # DECAYLINEAR(30) balances responsiveness and turnover reduction
    decayed_signal = DECAYLINEAR(raw_signal, 30)
    
    # 7. Final Ranking
    # Normalize across the cross-section
    return ZSCORE(RANK(decayed_signal))