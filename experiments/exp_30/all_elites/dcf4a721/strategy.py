from __future__ import annotations
import pandas as pd
from helper import SHIFT, DECAYLINEAR, ZSCORE, TS_MEAN, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking critical data fields
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Beta-neutral residualization to isolate stock-specific skill
    # Subtracting market exposure improves the beta-neutral book (B2) performance
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Amihud liquidity proxy for filtering/weighting
    # Suppress alpha in illiquid names where transaction costs dominate
    amihud = ret.abs() / (val.replace(0, 1e-6) + 1e-6)
    liquidity_weight = 1.0 / (1.0 + amihud * 1e6)

    # 3. Microstructure pressure: VWAP-Close divergence
    # Volume-weighted pressure highlights institutional order flow imbalance
    vwap_pressure = (c / v.replace(0, 1e-6)) - 1
    vol_norm = vol / TS_MEAN(vol, 60)
    signal = -1.0 * vwap_pressure * vol_norm

    # 4. Integrate residual return and liquidity weighting
    # Combine the microstructure signal with idiosyncratic returns
    alpha = (signal + res_ret) * liquidity_weight

    # 5. Low-pass filter for turnover control
    # DECAYLINEAR(120) increases persistence to survive the 3bp commission lag
    smoothed_alpha = DECAYLINEAR(alpha, 120)

    # 6. Rank-based normalization for ordinal stability
    # ZSCORE forces consistent distribution to facilitate long-only top-10 selection
    return ZSCORE(smoothed_alpha)