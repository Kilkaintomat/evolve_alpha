from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract inputs and unstack for cross-sectional operations
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: VWAP divergence weighted by turnover to capture flow imbalance
    # Rank(val) focuses execution alpha on liquid institutional names
    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)

    # 2. Idiosyncratic Mean Reversion (replaced momentum clone)
    # 60-day beta-residualized returns allow for faster adaptation to specific shocks
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    mean_rev = -1.0 * DECAYLINEAR(resid_ret, 60)

    # 3. Volatility Term Structure & Stability Filter
    # Parkinson range squared captures intraday noise; TS_STD captures vol-of-vol
    parkinson = np.log(np.maximum(high / (low + 1e-6), 1.0001))**2
    vol_short = TS_MEAN(parkinson, 20)
    vol_long = TS_MEAN(parkinson, 252)
    vol_stability = TS_STD(parkinson, 20) # Penalize rapid changes in intraday volatility
    
    # Scaling factor combines relative range volatility and stability penalty
    vol_regime = (vol_short / (vol_long + 1e-6)) + (vol_stability * 2.0)
    
    # 4. Composite Alpha Generation
    # Combine microstructure flow with idiosyncratic mean reversion
    raw_signal = (mean_rev - 0.3 * vwap_divergence) / (vol_regime + 0.1)
    
    # 5. Liquidity-weighted cross-sectional ranking
    # Use turnover-rank to abstain on names that cannot support book liquidity
    final_signal = raw_signal * RANK(val)

    # 6. Final cross-sectional normalization for top/bottom book selection
    return ZSCORE(final_signal)