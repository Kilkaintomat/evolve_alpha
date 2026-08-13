from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD, RSQUARE_T, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Macro Regime Adjustment: Scaled inverse volatility to handle regime sensitivity
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    oil_vol = (brent / brent.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (fx_vol + oil_vol + 1e-4)

    # 2. Residual Momentum with Trend-Consistency Filter
    # Use RSQUARE_T to prioritize consistent price paths, dampening noisy momentum
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 180) # Increased horizon for stability
    trend_quality = RSQUARE_T(resid_ret, 60)
    filtered_momentum = momentum * trend_quality

    # 3. Microstructure Signal: Corwin-Schultz spread
    # Capture liquidity friction as an independent alpha source
    hl_ratio = np.log(high / (low + 1e-6))**2
    micro_signal = -1.0 * TS_MEAN(hl_ratio, 5)

    # 4. Volatility Normalization: Penalize high residual variance
    res_std = TS_STD(resid_ret, 60)
    ivol_adj = 1.0 / (res_std + 1e-6)

    # 5. Composite Alpha Construction
    # Combined signal with momentum and microstructure; regime-adjusted for stability
    raw_signal = (filtered_momentum + 0.3 * micro_signal) * regime_adj * ivol_adj

    # 6. Final cross-sectional normalization
    # Z-score ensures stability across the cross-section
    return RANK(ZSCORE(raw_signal))