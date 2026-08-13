from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Residual Momentum: Idiosyncratic component with long 252-day decay
    # Enforcing persistence to lower turnover
    beta = REGBETA(ret, mkt, 120)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 252)

    # 2. Lead-Lag Alpha: Beta to lagged market returns
    # Captures delayed response to market-wide information
    lagged_beta = REGBETA(ret, mkt.shift(1), 252)
    lead_lag = lagged_beta * mkt.rolling(5).mean()

    # 3. Microstructure: VWAP divergence with adaptive volume-weighting
    # Using rank-based volume scaling to focus on institutional activity
    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)

    # 4. Volatility Regime: Parkinson range ratio for regime-aware scaling
    parkinson = np.log(np.maximum(high / (low + 1e-6), 1.0001))**2
    vol_regime = TS_MEAN(parkinson, 20) / (TS_MEAN(parkinson, 252) + 1e-6)
    
    # 5. Composite Alpha Construction
    # Combine momentum, lead-lag, and microstructure with volatility regime filtering
    raw_signal = (momentum + 0.5 * lead_lag - 0.1 * vwap_divergence) / (vol_regime + 0.5)
    
    # 6. Smooth Liquidity Interaction
    # Exponential rank-based liquidity filter to prioritize liquid names
    amihud = abs(ret) / (val + 1e-6)
    liq_filter = np.exp(-RANK(amihud.rolling(60).median()))
    final_signal = raw_signal * liq_filter

    # 7. Final cross-sectional normalization consistent with book constraints
    return ZSCORE(final_signal)