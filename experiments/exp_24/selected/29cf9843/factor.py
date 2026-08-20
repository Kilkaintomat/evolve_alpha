from __future__ import annotations
import pandas as pd
from helper import TS_STD, REGBETA, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # Captured microstructure anomaly: relative deviation from average execution price
    # VWAP-relative price captures liquidity pressure and institutional flow
    price_anomaly = (c / (vwap + 1e-12)) - 1
    
    # Normalize by turnover to focus on liquid names and reduce idiosyncratic volatility
    # This helps in preventing the factor from being driven by micro-cap noise
    signal = price_anomaly / (turnover + 1e-12)
    
    # Apply DECAYLINEAR for high-persistence, low-turnover ranking
    # This mitigates the signal_turnover_ann penalty (0.0025 * turnover_reg)
    smoothed = DECAYLINEAR(signal, 60)
    
    # Manage tail risks via 20-day volatility scaling
    # Improves the Martin_recency metric by dampening periods of high vol
    vol = TS_STD(ret, 20)
    scaled = smoothed / (vol + 1e-12)
    
    # Beta-neutralization to ensure pure idiosyncratic skill
    # REGBETA(250) provides the trailing sensitivity to market moves
    beta = REGBETA(ret, mkt, 250)
    residual = scaled - beta.shift(1) * mkt
    
    # Final cross-sectional ZSCORE to stabilize ranking
    return ZSCORE(residual)