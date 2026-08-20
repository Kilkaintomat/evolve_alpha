from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and volume for liquidity and momentum analysis
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    value = panel['value'].unstack('secid')
    
    # 1. VWAP deviation: A relative price measure to capture mean reversion or trend
    # Using 60-day decay to reduce turnover compared to the short 4-day window
    vwap_dev = DECAYLINEAR(close / vwap - 1, 60)
    
    # 2. Liquidity Flow: Price-Volume correlation proxying for institutional participation
    # Using 60-day window to stabilize the signal against daily noise
    flow = TS_CORR(close, volume, 60)
    
    # 3. Liquidity Depth: ADV to scale signal by reliable market interest
    adv = TS_MEAN(value, 60).clip(lower=1e6)
    liquidity_tilt = RANK(adv)
    
    # Combine microstructure factors into a single composite rank
    # This hybrid approach targets persistent liquidity anomalies
    raw_signal = vwap_dev + 0.5 * flow + 0.2 * liquidity_tilt
    
    # Smoothing to reduce rank autocorrelation and turnover costs
    # ZSCORE ensures that each bar's ranking is centered for the simulator
    return ZSCORE(DECAYLINEAR(raw_signal, 20))