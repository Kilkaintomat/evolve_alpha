from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data components for calculation
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    div = panel['div_yield'].unstack('secid')

    # 1. Microstructure: VWAP divergence weighted by turnover to isolate institutional conviction
    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)

    # 2. Microstructure: Gap reversal interaction with dividend quality
    # Combining overnight gaps with dividend yield reduces style overlap
    gap = (open_p / (close.shift(1) + 1e-6)) - 1.0
    intraday = (close / (open_p + 1e-6)) - 1.0
    micro_gap = -gap * RANK(intraday.abs() + 1e-6) * RANK(div)

    # 3. Path-Quality: Parkinson range volatility scaled to filter noise
    # Using a 180-day decay to increase stability and reduce signal churn
    parkinson = (np.log(np.maximum(high / (low + 1e-6), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 180)
    
    # 4. Residual Momentum: Isolate idiosyncratic component (250-bar decay for stability)
    # Beta estimation window 60 to be responsive to regime shifts
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 250)

    # 5. Integrate signals with rank-based scaling on liquidity
    # Pre-processing Amihud as a rank-based multiplier stabilizes variance
    amihud = (ret.abs() / (val + 1e-10)).rolling(60).median()
    liquidity_filter = RANK(-amihud)
    
    raw_signal = (momentum - (0.05 * vwap_divergence) + (0.02 * micro_gap)) * liquidity_filter
    
    # 6. Final normalization by volatility proxy and cross-sectional rank
    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)
    
    return ZSCORE(scaled_signal)