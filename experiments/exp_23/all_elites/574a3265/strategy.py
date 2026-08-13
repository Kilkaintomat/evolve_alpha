from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_STD, TS_MAX, TS_MIN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')

    # 1. Microstructure: VWAP divergence scaled by its own cross-sectional conviction
    # Divergence measures short-term price pressure relative to volume-weighted benchmarks
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    div_vol = TS_STD(vwap_div, 20)
    scaled_vwap_div = vwap_div / (div_vol + 1e-6)
    
    # 2. Residual Momentum: Idiosyncratic component with long-horizon decay
    # Using 252-day decay for structural trend persistence
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 252)

    # 3. Path Quality: Measure price relative to 60-day range
    # Captures behavioral 'over-extension' or 'under-extension' dynamics
    h60 = TS_MAX(high, 60)
    l60 = TS_MIN(low, 60)
    path_quality = (close - l60) / (h60 - l60 + 1e-6)

    # 4. Integrate components: Momentum + microstructure pressure + behavioral path filter
    # Added a negative path_quality bias to capture mean-reversion near cycle peaks
    raw_signal = momentum - 0.15 * scaled_vwap_div - 0.1 * path_quality
    
    # 5. Continuous Liquidity Weighting: Sigmoid-based weight to avoid binary cutoffs
    # Captures liquidity-driven anomalies effectively without truncating the universe
    amihud = (ret.abs() / (val + 1e-6)).rolling(60).median()
    liq_rank = RANK(amihud)
    liq_weight = 1.0 / (1.0 + np.exp(10 * (liq_rank - 0.5)))
    
    # 6. Final Signal Construction: Scale by liquidity and smooth with EMA
    # EMA smoothing reduces turnover and high-frequency churn-induced noise
    final_signal = EMA(raw_signal * liq_weight, 5)
    
    # Final cross-sectional normalization provides the stable ranking needed for the long-only book
    return ZSCORE(final_signal)