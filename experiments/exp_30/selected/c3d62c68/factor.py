from __future__ import annotations
import pandas as pd
from helper import REGBETA, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary price, volume, and market data for residualization
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Capture microstructure anomaly: VWAP to Close ratio indicates potential intraday reversal
    # Liquidity-conditioned mechanism: stocks trading significantly above VWAP are often overextended
    raw_signal = vwap / c
    
    # 2. Smooth signal with EMA to reduce churn and improve signal persistence
    # Prevents high-frequency noise from dominating the ranking
    smoothed_signal = EMA(raw_signal, 10)
    
    # 3. Residualize against market returns to isolate stock-specific alpha
    # Estimate beta over 250 bars and subtract market exposure
    # This addresses the negative B2_net_pnl bottleneck identified in parents
    beta = REGBETA(smoothed_signal, mkt, 250)
    residual_signal = smoothed_signal - beta.shift(1) * mkt
    
    # 4. Cross-sectional normalization to ensure stable ranking distribution
    # ZSCORE improves sensitivity to the tails of the distribution
    return ZSCORE(residual_signal)