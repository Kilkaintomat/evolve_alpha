from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_STD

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
    brent = panel['brent'].unstack('secid')
    div_yield = panel['div_yield'].unstack('secid')

    # 1. Macro Regime Adjustment: Scaled inverse volatility from oil and currency to protect alpha
    # Using rolling 60-day window to maintain adaptive regime sensitivity
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    oil_vol = (brent / brent.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (np.sqrt(fx_vol + oil_vol + 1e-4))

    # 2. Institutional Flow: VWAP divergence scaled by value turnover
    # Captures price-volume pressure indicative of institutional accumulation
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    vwap_signal = vwap_div * RANK(val)

    # 3. Residual Momentum: Idiosyncratic component with moderate decay for better responsiveness
    # 126-day window captures persistent trends while reacting faster than 252-day variants
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 126)

    # 4. Volatility Normalization: Parkinson range reflects intraday dispersion
    # Using EMA to smooth the volatility proxy and reduce signal flickering
    park = np.log(np.maximum(high / (low + 1e-8), 1.0001))**2
    vol_proxy = EMA(park, 60)

    # 5. Dividend Yield Component: Additive alpha for dividend anticipation
    # Lagged 252-bar dividend yield helps identify value-leaning persistent performers
    div_signal = div_yield.shift(252)

    # 6. Composite Alpha Construction
    # Combine momentum, vwap flow, and dividend yield with regime-aware scaling
    raw_signal = (momentum + 0.3 * div_signal - 0.2 * vwap_signal) * regime_adj
    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)

    # 7. Final cross-sectional normalization consistent with book constraints
    # Use RANK here to ensure a clean uniform mapping across the 50-name cross-section
    return RANK(scaled_signal)