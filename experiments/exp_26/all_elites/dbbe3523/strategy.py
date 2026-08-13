from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, ZSCORE, DECAYLINEAR, DELTA, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market data to maintain cross-sectional consistency
    ret = panel['ret'].unstack('secid')
    close = panel['adj_close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Microstructure Pressure: Divergence of Price from VWAP
    # Pressure acts as a mean-reversion signal after institutional execution
    pressure = (close - vwap) / (close + 1e-9)

    # 2. Institutional Conviction: Liquidity-weighted trend
    # EMA captures persistent medium-term trend performance
    trend = EMA(ret * vol, 60) / (EMA(vol, 60) + 1e-9)

    # 3. Macro-Regime Filter: Brent oil trend conditioned on recent price action
    # Conditioning signal alignment based on macro price momentum
    trend_filter = SIGN(DELTA(brent, 20))

    # 4. Dynamic Range-based Risk Scaling
    # Parkinson range volatility captures intraday price discovery
    parkinson_vol = np.sqrt((np.log(high / (low + 1e-9))**2).rolling(20).mean())
    risk_gate = 1.0 / (1.0 + parkinson_vol)

    # 5. Signal Synthesis: Combine components with sign-flip and macro conditioning
    # Flipping signs to correct negative IC observed in parent strategy
    raw_signal = (RANK(pressure) - RANK(trend)) * risk_gate * trend_filter

    # 6. Smoothing to reduce turnover
    # Reduced window to 15 to increase sensitivity to short-term alpha
    smoothed_signal = DECAYLINEAR(raw_signal, 15)

    # 7. Final Normalization for beta-neutral book stability
    return ZSCORE(smoothed_signal)