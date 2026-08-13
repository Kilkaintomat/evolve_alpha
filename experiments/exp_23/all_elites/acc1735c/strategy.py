from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core market data for signal construction
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    
    # 1. Microstructure: VWAP divergence captures institutional mean-reversion
    vwap_divergence = (close / (vwap + 1e-6)) - 1.0
    
    # 2. Residual Momentum: Stable trend signal using 120-bar decay
    # Longer window reduces churn compared to short-term EMAs
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 120)
    
    # 3. Macro-Regime Filter: Combine FX and Oil volatility to identify regimes
    # MOEX is highly sensitive to Brent; using both improves stability
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    oil_vol = (brent / brent.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (fx_vol + oil_vol + 1e-6)
    
    # 4. Liquidity: Amihud-based filter with smoothed sigmoid scaling
    # Smoothed transition avoids abrupt signal cutoffs for better universe coverage
    amihud = (ret.abs() / (val + 1e-6)).rolling(60).median()
    liq_filter = 1.0 / (1.0 + np.exp(5.0 * (amihud - amihud.rolling(120).median())))
    
    # 5. Composite Signal: Momentum with VWAP divergence and macro-regime scaling
    raw_signal = (momentum - 0.3 * vwap_divergence) * regime_adj
    
    # 6. Final Signal: Apply liquidity filter and cross-sectional normalize
    # ZSCORE for robust ranking across the liquid universe
    final_signal = raw_signal * liq_filter
    return ZSCORE(final_signal)