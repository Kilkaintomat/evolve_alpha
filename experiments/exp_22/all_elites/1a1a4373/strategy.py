from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel components for transformation
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    lc = panel['close'].unstack('secid').shift(1)
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Structural Trend: Smoothed momentum using 60-day EMA to reduce churn
    trend = EMA(ret, 60)
    
    # 2. Microstructure: Close/VWAP deviation captures price-volume divergence
    # Using a 20-day EMA to smooth out intraday noise
    pressure = EMA(c / vwap.replace(0.0, np.nan), 20)
    
    # 3. Overnight sentiment: Captured as gap component independent of price trend
    gap = (o / lc) - 1.0
    
    # 4. Macro-Conditioning: Additive oil-trend tilt to avoid sign-flips from multiplicative scaling
    brent_trend = EMA(brent.pct_change(), 20).clip(-0.5, 0.5)
    
    # 5. Volatility Scaling: Use 60-day STD as risk denominator
    # Rank-standardized to improve cross-sectional dispersion
    risk = RANK(TS_STD(ret, 60))
    
    # 6. Liquidity-adjustment: Use volume to dampen high-turnover signals
    liq = RANK(vol)
    
    # 7. Composite Alpha construction
    # Combining trend, pressure, and gap, modulated by macro regime
    # SIGNEDPOWER(..., 1.2) provides non-linear emphasis on the cross-sectional tails
    raw_signal = SIGNEDPOWER(RANK(trend - pressure + gap + brent_trend), 1.2)
    
    # Final ranking with volatility and liquidity normalization
    # Dividing by risk and liq ensures higher-risk/lower-liquidity names are penalized,
    # improving Sharpe and reducing turnover costs
    final_factor = RANK(raw_signal) / (0.5 + risk + liq)
    
    return final_factor