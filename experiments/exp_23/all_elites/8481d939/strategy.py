from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, RSQUARE_T, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Macro Regime Adjustment: Dual volatility scaling (USDRUB + BRENT)
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    oil_vol = (brent / brent.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (fx_vol + oil_vol + 1e-4)

    # 2. Abnormal Liquidity: Relative Turnover as a proxy for microstructure shocks
    med_vol = vol.rolling(60).median()
    rel_turnover = (vol / (med_vol + 1e-6))
    vwap_signal = ((close / (vwap + 1e-6)) - 1.0) * RANK(rel_turnover)

    # 3. Lead-Lag: Market sensitivity and delayed diffusion
    beta = REGBETA(ret, mkt, 60)
    lead_lag = beta * mkt.shift(1)

    # 4. Path-Quality: Parkinson range normalized by Trend R^2 to enforce persistence
    park = np.log(np.maximum(high / (low + 1e-8), 1.0001))**2
    vol_proxy = EMA(park, 60)
    trend_quality = RSQUARE_T(close, 120)

    # 5. Residual Momentum: Idiosyncratic component with long decay (500 bars) to reduce churn
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 500)

    # 6. Composite Alpha Construction
    # Combine momentum, lead-lag, and microstructure, scaled by macro-vol and trend stability
    raw_signal = (momentum * trend_quality) + (0.5 * lead_lag) - (0.2 * vwap_signal)
    scaled_signal = (raw_signal / (np.sqrt(vol_proxy) + 1e-6)) * regime_adj

    # 7. Final cross-sectional normalization consistent with book constraints
    return RANK(ZSCORE(scaled_signal))