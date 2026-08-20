from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, TS_MEAN, TS_STD, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing
    # Using adjusted prices for return-based signals to ensure consistency
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    r = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Beta-neutralized momentum: 60-day window minimizes noise compared to short-term reversals
    beta = REGBETA(r, mkt_ret, 60).shift(1)
    res_ret = r - beta * mkt_ret
    trend = EMA(res_ret, 60)

    # 2. Adaptive Macro Regime: Z-score of USDRUB trend instead of simple sign
    # Allows for granular modulation of exposure based on currency strength
    usd_delta = (usdrub / usdrub.shift(60)) - 1.0
    usd_regime = (usd_delta - TS_MEAN(usd_delta, 252)) / (TS_STD(usd_delta, 252) + 1e-9)

    # 3. Microstructure: Parkinson range vol to dampen noisy trends
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_norm = EMA(park, 60)

    # 4. Liquidity: Relative volume measure to prioritize liquid names
    adv = TS_MEAN(v, 60)
    rel_liquidity = RANK(v / adv.replace(0, 1e-9))

    # 5. Composite Signal: Combine trend, liquidity, and macro regime normalization
    # Use DECAYLINEAR for persistence and parkinson-vol for volatility scaling
    raw_signal = (RANK(trend) * 0.7 + RANK(rel_liquidity) * 0.3) * usd_regime
    final_signal = DECAYLINEAR(raw_signal / (vol_norm + 1e-9), 20)

    # 6. Return the RANK of the signal for cross-sectional stability
    return RANK(final_signal)