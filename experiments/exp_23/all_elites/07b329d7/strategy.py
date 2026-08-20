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
    turnover = panel['turnover'].unstack('secid')

    # 1. Residual Momentum: Idiosyncratic component with long 360-day decay
    beta = REGBETA(ret, mkt, 120)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 360)

    # 2. Liquidity-Beta: Sensitivity to market-wide turnover shocks
    mkt_turnover = turnover.mean(axis=1)
    amihud = abs(ret) / (val + 1e-6)
    liq_beta = REGBETA(amihud, mkt_turnover, 60)
    micro_signal = -liq_beta * RANK(amihud)

    # 3. Microstructure: VWAP divergence with rank-based volume weight
    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)

    # 4. Volatility Regime: Parkinson range volatility standard deviation
    parkinson = np.log(np.maximum(high / (low + 1e-6), 1.0001))**2
    vol_regime = parkinson.rolling(20).std() + 0.1
    
    # 5. Composite Alpha Construction
    raw_signal = (0.7 * momentum + 0.3 * micro_signal - 0.1 * vwap_divergence)
    
    # 6. Smooth Volatility Normalization: Normalize full signal by Parkinson vol
    normalized_signal = raw_signal / (vol_regime + 0.5)

    # 7. Soft Liquidity Filter: Use tanh to provide smooth participation instead of binary threshold
    liq_rank = RANK(turnover.rolling(60).median())
    final_signal = normalized_signal * (0.5 * (1.0 + np.tanh(10 * (liq_rank - 0.1))))

    # 8. Final cross-sectional normalization consistent with book constraints
    return ZSCORE(final_signal)