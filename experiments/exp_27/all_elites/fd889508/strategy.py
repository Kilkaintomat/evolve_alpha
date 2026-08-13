from __future__ import annotations
import numpy as np
import pandas as pd
from helper import ZSCORE, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract basic inputs, aligning with the beta-neutral fitness requirement
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # Calculate beta-residual returns to isolate idiosyncratic alpha
    beta = REGBETA(ret, mkt, 250).shift(1)
    resid_ret = ret - beta * mkt
    
    # Capture overnight gaps as a separate microstructure component
    gap = (o / c.shift(1)) - 1
    
    # Define intraday range volatility as a denominator for normalization
    range_vol = (h - l) / c
    
    # Macro-conditioned signal: interaction of residual returns and trend of USDRUB
    # USDRUB trend is normalized using a 20-day lookback
    fx_trend = (usdrub / usdrub.shift(20)) - 1
    
    # Combine microstructure components: residual returns + gap, weighted by FX trend
    # We utilize residual returns to remain neutral to the market
    raw_signal = (resid_ret + gap) * fx_trend
    
    # Normalization by range volatility to reduce signal sensitivity to noise
    normalized_signal = raw_signal / (range_vol + 1e-6)
    
    # Apply cross-sectional ZSCORE to ensure stable distribution for the beta-neutral book
    zscored_signal = ZSCORE(normalized_signal)
    
    # Smooth with EMA to reduce turnover and align with information decay
    # Half-life of 10 bars provides a balance between persistence and responsiveness
    return EMA(zscored_signal, 10)