from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, DELTA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Beta interaction to replace static momentum
    # Captured as the product of FX trend and stock sensitivity to market
    usd_delta = EMA(DELTA(np.log(usdrub), 60), 60)
    beta = REGBETA(ret, mkt_ret, 63).shift(1)
    macro_interaction = ZSCORE(RANK(usd_delta) * RANK(beta))

    # 2. Volatility Control: Faster reaction (21d) to Parkinson range
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (np.log1p(EMA(park, 21)) + 1e-9)

    # 3. Enhanced Liquidity Shock: Amihud + VWAP-to-Close deviation
    # Captures execution pressure by looking at price movement vs volume and intraday price divergence
    amihud = (ret.abs() / v.replace(0, 1e-9)).replace([np.inf, -np.inf], np.nan)
    vwap_dev = (c / vwap.replace(0, 1e-9)) - 1.0
    liq_shock = ZSCORE(RANK(amihud / TS_MEAN(amihud.fillna(method='ffill'), 63)) + RANK(vwap_dev))

    # 4. Information Diffusion: Optimized overnight gap signal
    gap = (o / c.shift(1).replace(0, 1e-9)) - 1.0
    gap_signal = ZSCORE(RANK(gap / (TS_STD(ret, 20) + 1e-9)))

    # 5. Composite Alpha Construction via ZSCORE reweighting
    # Balanced to prioritize non-momentum alpha sources
    raw_signal = (0.4 * macro_interaction + 0.3 * gap_signal - 0.3 * liq_shock) * vol_dampener

    # 6. Smoothing: Reduced decay window to 10 to enable faster regime adaptation
    return RANK(DECAYLINEAR(raw_signal, 10))