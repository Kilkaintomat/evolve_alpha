from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, ZSCORE, REGBETA
from seed_pools.ops import SMA_CN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract input data as wide frames for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # Calculate Parkinson volatility proxy: (ln(high/low))^2 over 60 bars
    # Parkinson range volatility captures intraday price dispersion better than daily returns,
    # providing a robust measure of risk without relying on trend-following slope.
    parkinson_vol = (np.log(high / low + 1e-9) ** 2)
    
    # Smooth volatility and turnover over 60 days to reduce noise in the signal
    vol_smooth = SMA_CN(parkinson_vol, 60, 1)
    turnover_smooth = SMA_CN(turnover, 60, 1)
    
    # Normalize by turnover to identify stocks where volatility exceeds typical liquidity impact.
    # High values indicate potential microstructure inefficiencies often mean-reverting.
    raw_signal = vol_smooth / (turnover_smooth + 1e-9)
    
    # Beta-residualization: isolate idiosyncratic microstructure alpha by removing market sensitivity.
    # Use a 120-day window to remain responsive to MOEX regime shifts but avoid overfitting.
    beta = REGBETA(ret, mkt_ret, 120)
    signal_residual = raw_signal - (beta * mkt_ret.reindex(raw_signal.index, method='ffill'))
    
    # Final cross-sectional standardization
    return ZSCORE(RANK(signal_residual))