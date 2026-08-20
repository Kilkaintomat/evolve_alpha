from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, RANK, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data for microstructure and return signals
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Price Pressure: VWAP deviation captures short-term mean reversion potential
    vwap_spread = (vw - c) / (c + 1e-8)
    
    # 2. Illiquidity: Amihud proxy (|return|/value) linked to forward performance
    # Log transform dampens extreme spikes in illiquidity during market stress
    amihud = np.log1p(ret.abs() / (val + 1e-6))
    
    # 3. Microstructure Interaction: Combine vwap spread with illiquidity to capture price impact
    # Use abnormal volume to weigh signal by liquidity confidence
    avg_vol = vol.rolling(60, min_periods=30).mean()
    abnormal_vol = np.log1p(vol / (avg_vol + 1e-8))
    signal = vwap_spread * abnormal_vol * amihud

    # 4. Parkinson Volatility: Use a smoothed range estimate to normalize risk-adjusted signal
    # 20-bar rolling mean of (H/L) squared provides a stable risk denominator
    parkinson_vol = ((h / (lo + 1e-8))**2).rolling(20).mean().pow(0.5)
    scaled_signal = signal / (parkinson_vol + 1e-9)

    # 5. Residualization: Isolate idiosyncratic component with a 60-day beta window
    beta = REGBETA(ret, mkt, 60)
    resid_signal = scaled_signal - (beta.shift(1) * mkt)

    # 6. Smoothing: Increase EMA window to 60 to target lower churn and better RankICIR
    # This reduces signal noise and improves long-only book consistency
    smoothed = EMA(resid_signal, 60)

    # 7. Final Ranking: Cross-sectional rank ensures market and style-neutral participation
    return RANK(smoothed)