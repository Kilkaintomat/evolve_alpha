from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core primitives
    close = panel['close'].unstack('secid')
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
    
    # 3. Liquidity Conditioning
    # Use a longer 120-bar ADV window to identify structural liquidity, filtering transient volume noise
    adv120 = TS_MEAN(vol, 120)
    liq_norm = turnover / (adv120 + 1e-6)
    
    # 4. Signal Synthesis
    # Combine pressure and volatility-adjusted returns with a dynamic weights blend
    raw_signal = (vwap_pressure * 0.6) + (vol_adj_ret * 0.4)
    
    # 5. Smoothing with extended decay
    # DECAYLINEAR(45) reduces turnover to improve net PnL by lowering execution friction
    decayed_signal = DECAYLINEAR(raw_signal * liq_norm, 45)
    
    # 6. Final Ranking
    # ZSCORE and RANK ensure the factor is cross-sectionally stable for beta-neutral projection
    return ZSCORE(RANK(decayed_signal))