from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_STD, ZSCORE, CORR, EMA, REGBETA, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core market data
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    
    # 1. Overnight and Intraday Decomposition
    # Captures non-continuous and continuous price movement independently
    gap = np.log(o / c.shift(1))
    intraday = np.log(c / o)
    
    # 2. Microstructure Conviction
    # CORR tracks flow conviction; abnormal volume validates the strength of the trend
    conviction = CORR(ret, v, 40)
    abnormal_vol = v / v.rolling(60).mean()
    
    # 3. Regime Conditioning
    # Align signal direction with the 60-day Brent price trend to capture macro alpha
    brent_ret = brent / brent.shift(60) - 1.0
    regime_tilt = brent_ret.rolling(60).mean()
    
    # 4. Volatility Normalization
    # Using TS_RANK to robustly scale the signal across the cross-section
    vol_damp = TS_RANK(TS_STD(ret, 20), 60)
    
    # 5. Composite Mechanism
    # Interaction: Combine trends, scale by volume conviction and regime bias, 
    # then normalize by ranks of historical volatility
    trend = EMA(gap + intraday, 10)
    combined = (trend * conviction * abnormal_vol * regime_tilt) / (vol_damp + 1e-6)
    
    # Return ZSCORE to standardize the cross-sectional ranking
    # Standardizing makes the signal harness-ready for the beta-neutral book
    return ZSCORE(combined)