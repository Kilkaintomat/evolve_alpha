from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, TS_CORR, RANK, ZSCORE, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extracting necessary data and unstacking for processing
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    lo = panel['low'].unstack('secid')
    hi = panel['high'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Microstructure Alpha: Volatility-normalized intraday price pressure
    # Flipped sign to match inversion insight
    intraday_p = -1.0 * ((lo + o) - (2 * vw)) / (hi - lo + 1e-9)
    
    # Volatility scaling to enhance stability
    vol_scale = TS_STD(ret, 60)
    scaled_p = intraday_p / (vol_scale + 1e-9)
    
    # 2. Market Lead-Lag: capture delayed response of individual names to market movements
    # Using correlation of asset return to lagged market return
    lead_lag = TS_CORR(ret, mkt_ret.shift(1), 20)
    
    # 3. Liquidity filter: Use volume-to-value mean to identify stable active regimes
    adv60 = TS_MEAN(val, 60)
    liquidity_gate = val / (adv60 + 1e-9)
    
    # 4. Consolidated smoothing: Reduced from 30 to 10 to improve decay/responsiveness
    # Combined components into the alpha construction
    combined = DECAYLINEAR(RANK(scaled_p), 10) + DECAYLINEAR(RANK(lead_lag), 10)
    
    # Final alpha construction with liquidity-gating
    # Final signal is ZSCORE-normalized for the cross-sectional ranking
    final_alpha = combined * np.sqrt(liquidity_gate)
    
    return ZSCORE(final_alpha)