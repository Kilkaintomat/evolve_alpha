from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs for robust cross-sectional processing
    close = panel['close'].unstack('secid')
    open_price = panel['open'].unstack('secid')
    close_prev = close.shift(1)
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Structural Alpha: Overnight Gap component (Log returns Open/Close_prev)
    # Captures overnight news sentiment, less correlated with intraday liquidity
    gap = np.log(open_price / (close_prev + 1e-8))
    
    # 2. Residual Momentum: Idiosyncratic component extraction
    # 60-day beta provides adaptive market-neutrality
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)

    # 3. Microstructure: VWAP divergence as a mean-reverting signal
    # Damped by EMA to prevent extreme high-frequency spikes
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    micro = EMA(ZSCORE(vwap_div), 21)

    # 4. Multi-scale smoothing to reduce churn
    # Combines short-term trend in residuals with long-term macroeconomic-scale momentum
    momentum = DECAYLINEAR(resid_ret, 120) + 0.5 * gap
    
    # 5. Parkinson-based volatility scaling to manage tail risk
    # Parkinson range provides a more robust estimator than daily standard deviation
    park = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_scale = EMA(park, 60).apply(np.sqrt)
    
    # 6. Liquidity constraint: Amihud proxy using 60-day median
    amihud = (resid_ret.abs() / (val + 1e-10)).rolling(60).median()
    liq_adj = RANK(-amihud)

    # 7. Composite Alpha Construction
    # Balance macro-momentum, structural gaps, and mean-reversion, scaled by volatility/liquidity
    raw_signal = (momentum - 0.3 * micro) / (vol_scale + 1e-6)
    final_signal = raw_signal * liq_adj

    # 8. Final cross-sectional normalization for stable long-only book participation
    return RANK(final_signal)