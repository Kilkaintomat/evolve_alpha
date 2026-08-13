from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: VWAP divergence smoothed to filter noise
    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0)
    
    # 2. Path-Quality: Parkinson range volatility normalized by trend R^2
    # Parkinson range captures intraday vol more accurately than return-based std
    parkinson = (np.log(np.maximum(high / (low + 1e-6), 1.0001))**2)
    vol_proxy = EMA(parkinson, 120)
    
    # 3. Residual Momentum: Idiosyncratic component with long-horizon decay
    # 180-day decay window enforces persistence and reduces churn
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 180)

    # 4. Macro-tilt: Normalize by USDRUB volatility to adjust for regimes
    # This reduces style correlation by conditioning on macro-risk
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (fx_vol + 1e-6)

    # 5. Integrate momentum and microstructure
    # Momentum is the primary driver, divergence is the microstructure adjustment
    raw_signal = (momentum - 0.2 * vwap_divergence) * regime_adj
    
    # 6. Quality Filter: AMI-HUD based liquidity filter
    # Rank-based filter ensures we only trade the most liquid, tradable assets
    amihud = (ret.abs() / (val + 1e-6)).rolling(60).median()
    liq_filter = 1.0 - RANK(amihud)
    
    # 7. Final Normalization: Scale by vol and ZSCORE
    scaled_signal = (raw_signal * liq_filter) / (np.sqrt(vol_proxy) + 1e-6)
    return ZSCORE(scaled_signal)