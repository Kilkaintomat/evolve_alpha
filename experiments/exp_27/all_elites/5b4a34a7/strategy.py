from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume for microstructure analysis
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # 1. Microstructure pressure: (Close/VWAP - 1)
    # Captures intraday divergence, a structural inefficiency in MOEX liquidity
    vwap_pressure = (close / vwap) - 1
    
    # 2. Parkinson Volatility: robust measure of daily range dispersion
    # Used to normalize the pressure signal, penalizing names with extreme intraday moves
    log_range = (np.log(high / low)**2) / (4 * np.log(2))
    vol_adj = TS_MEAN(log_range, 20).pow(0.5)
    
    # 3. Abnormal Volume weighting: focus on high-conviction liquidity
    # Normalizing by 60-day mean to capture institutional-scale flow
    vol_mean = TS_MEAN(volume, 60)
    abnormal_vol = volume / (vol_mean + 1e-9)
    
    # 4. Hybrid Signal Construction
    # Normalized pressure signal interacts with volume intensity to prioritize alpha
    # Divide by volatility to scale for risk, suppressing lottery-risk stocks
    raw_signal = (vwap_pressure * abnormal_vol) / (vol_adj + 1e-6)
    
    # 5. Multi-scale decay (63-bar)
    # Aligning signal decay with institutional quarterly cycles to improve decay horizon
    # and significantly reduce turnover regularizer penalty (turnover_reg)
    smoothed = DECAYLINEAR(raw_signal, 63)
    
    # FINAL: ZSCORE(RANK) for cross-sectional stability
    # Provides a clean distribution for the beta-neutral book projection (B2)
    return ZSCORE(RANK(smoothed))