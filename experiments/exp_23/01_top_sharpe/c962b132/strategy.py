from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, RANK, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price and volume data extraction
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Microstructure signal: Price deviation from VWAP
    # Captures intraday execution pressure imbalances
    price_vwap_dev = (c / vwap) - 1.0
    
    # 2. Liquidity weighting to filter noise
    # Normalizing by median volume highlights abnormal volume spikes
    rel_vol = vol / vol.rolling(60).median()
    signal = price_vwap_dev * rel_vol
    
    # 3. Smooth the signal to reduce churn and increase stability
    # Extended window to 120 days to capture more persistent, low-turnover inefficiencies
    smoothed_dev = DECAYLINEAR(signal, 120)
    
    # 4. Beta-residualization to isolate idiosyncratic alpha
    # Removing systematic risk exposure improves long-short book performance
    # Using a 252-day window for robust beta estimation
    beta = REGBETA(ret, mkt, 252)
    residual_alpha = smoothed_dev - (beta.shift(1) * mkt)
    
    # 5. Cross-sectional ranking
    # Ensures distribution stability across the 50-stock universe
    return RANK(residual_alpha)