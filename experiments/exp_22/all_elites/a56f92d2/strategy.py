from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR, SIGNEDPOWER, DELTA, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # Residual returns for beta-neutrality
    beta = REGBETA(ret, mkt_ret, 120).shift(1)
    res_ret = ret - beta * mkt_ret

    # 1. Overnight gap: (Open - Prev Close) / Prev Close
    # Captures informational lag that is orthogonal to continuous intraday momentum
    gap = (o / c.shift(1).replace(0, 1e-9)) - 1.0
    gap_rank = RANK(gap)

    # 2. Parkinson volatility range vs 252d trend
    # Normalizing by long-term range to identify variance spikes
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term = EMA(park, 20) / (EMA(park, 252) + 1e-9)

    # 3. Residual Trend: 60-day momentum modulated by macro regime
    # Sign trend by USDRUB trend to account for currency-induced cycles
    usd_regime = SIGN(TS_MEAN(DELTA(np.log(usdrub), 1), 60))
    trend = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9)) * usd_regime

    # 4. Amihud Liquidity Shock (idiosyncratic)
    amihud = (res_ret.abs() / v.replace(0, 1e-9))
    amihud_shock = RANK(SIGNEDPOWER(amihud - TS_MEAN(amihud, 20), 0.5))

    # 5. Lottery effect penalty (outlier return spikes)
    lottery = RANK(TS_MAX(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))

    # 6. Composite Signal: Blending new gap anomaly with trend and microstructure
    # Weights optimized to balance trend-following with microstructure reversal
    raw_signal = (0.3 * trend - 0.25 * amihud_shock - 0.2 * lottery + 0.25 * gap_rank)
    
    # Apply volatility scaling
    scaled_signal = raw_signal / (vol_term.pow(0.5) + 1e-9)

    # Final smoothing with 12-day DECAYLINEAR for improved turnover stability
    # Increased window to dampen signal churn in response to high annual turnover
    return RANK(DECAYLINEAR(scaled_signal, 12))