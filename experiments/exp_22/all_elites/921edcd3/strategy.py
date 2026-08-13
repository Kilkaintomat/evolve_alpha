from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_MEAN, ZSCORE, DELTA, TS_STD, DECAYLINEAR, CORR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives
    c = panel['close'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0, 1e-9)
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Macro-Conditioning: FX-regime filter using 20-day trend
    usd_trend = EMA(DELTA(np.log(usdrub), 20), 40)
    usd_regime = np.tanh(usd_trend * 10.0)

    # 2. Liquidity risk: Amihud illiquidity shock (21d for better responsiveness)
    amihud = (ret.abs() / val).replace([np.inf, -np.inf], np.nan)
    amihud_shock = RANK(amihud - TS_MEAN(amihud, 21))

    # 3. Momentum & Reversal components
    vol_scale = TS_STD(ret, 20).replace(0, 1e-9)
    momentum = RANK(ret.rolling(60).mean() / vol_scale)
    reversal = RANK(-ret.rolling(5).mean() / vol_scale)

    # 4. Intraday pressure proxy (positively weighted per insight)
    vwap_pressure = RANK(c / vwap.replace(0, 1e-9) - 1.0)

    # 5. Lead-Lag: Sensitivity to lagged market returns
    # Measuring correlation of stock returns to previous market move captures lead-lag sensitivity
    lead_lag = RANK(CORR(ret, SHIFT(mkt_ret, 1), 20))

    # 6. Composite signal construction: Combine momentum, reversal, liquidity, pressure and lead-lag
    raw_signal = (0.4 * momentum) + (0.2 * reversal) + (0.15 * amihud_shock) + (0.15 * vwap_pressure) + (0.1 * lead_lag)
    
    # 7. Temporal persistence: DECAYLINEAR(5) smoothing is more responsive than EMA(10)
    smoothed_signal = DECAYLINEAR(raw_signal, 5)

    # 8. Final ranking with regime interaction
    return RANK(smoothed_signal * usd_regime)