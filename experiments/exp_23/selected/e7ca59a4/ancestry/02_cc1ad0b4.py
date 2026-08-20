from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, RSQUARE_T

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

    # 1. Macro Regime Adjustment: Normalize by USDRUB volatility
    # Dampens signal strength when FX volatility is high to prevent regime-based whipsaws
    fx_ret = (usdrub / usdrub.shift(1) - 1.0)
    fx_vol = fx_ret.rolling(60).std()
    regime_adj = 1.0 / (fx_vol + 1e-4)

    # 2. Microstructure: VWAP-close divergence, rank-weighted
    # Captures intraday mean-reversion with institutional participation bias
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    vwap_signal = vwap_div * RANK(val)

    # 3. Path-Quality: Parkinson range normalized by Trend R^2
    # Parkinson range provides robust intraday volatility; R^2 ensures we only trade persistent trends
    park = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_proxy = EMA(park, 120)
    trend_quality = RSQUARE_T(close, 120)

    # 4. Residual Momentum: Idiosyncratic component with long decay
    # Extended decay to 252 days to strictly enforce persistence and lower turnover
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 252)

    # 5. Composite Alpha Construction
    # Combining momentum, trend quality, and microstructure; scaling by vol and macro regime
    raw_signal = (momentum * trend_quality) - (0.2 * vwap_signal)
    scaled_signal = (raw_signal / (np.sqrt(vol_proxy) + 1e-6)) * regime_adj

    # 6. Final normalization to cross-sectional ranks
    # Returning rank ensures the signal is stable and compatible with long-only book constraints
    return RANK(ZSCORE(scaled_signal))