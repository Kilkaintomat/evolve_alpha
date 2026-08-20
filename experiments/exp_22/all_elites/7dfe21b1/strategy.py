from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_MEAN, ZSCORE, DELTA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for cross-sectional processing
    c = panel['close'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0, 1e-9)
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Macro-Conditioning: FX-regime filter using 20-day trend
    usd_trend = EMA(DELTA(np.log(usdrub), 20), 40)
    usd_regime = np.tanh(usd_trend * 10.0)

    # 2. Liquidity risk: Amihud illiquidity shock
    amihud = (ret.abs() / val).replace([np.inf, -np.inf], np.nan)
    amihud_shock = RANK(amihud - TS_MEAN(amihud, 63))

    # 3. Momentum & Reversal components
    # Volatility scaling (20d) captures regime-switching risk and dampens noise
    vol_scale = TS_STD(ret, 20).replace(0, 1e-9)
    momentum = RANK(ret.rolling(60).mean() / vol_scale)
    reversal = RANK(-ret.rolling(5).mean() / vol_scale)

    # 4. Intraday pressure proxy (Close vs VWAP)
    vwap = panel['vwap'].unstack('secid')
    vwap_pressure = RANK(c / vwap.replace(0, 1e-9) - 1.0)

    # 5. Composite signal construction: Rank aggregation to ensure stability
    # Using additive ranks limits the impact of individual signal noise
    raw_signal = (0.5 * momentum) + (0.3 * reversal) + (0.1 * amihud_shock) - (0.1 * vwap_pressure)
    
    # 6. Temporal persistence: EMA smoothing to reduce daily turnover
    # Lowering the decay factor prevents the book from churning due to minor noise
    smoothed_signal = EMA(raw_signal, 10)

    # 7. Final cross-sectional ranking
    return RANK(smoothed_signal * usd_regime)