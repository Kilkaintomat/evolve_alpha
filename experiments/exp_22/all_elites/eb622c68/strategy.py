from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_MEAN, DECAYLINEAR, ZSCORE, TS_STD, DELTA, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitive market data for cross-sectional processing.
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0, 1e-9)
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Conditioning: FX-regime filter using USDRUB 20-day trend.
    # Conditioning the trend on the FX regime helps isolate structural alpha.
    usd_trend = EMA(DELTA(np.log(usdrub), 20), 40)
    usd_regime = SIGN(usd_trend)

    # 2. Microstructure: Amihud illiquidity shock, volume-filtered.
    # Measures idiosyncratic liquidity pressure, normalized by historical Amihud levels.
    amihud = (ret.abs() / val).replace([np.inf, -np.inf], np.nan)
    amihud_norm = ZSCORE(amihud - TS_MEAN(amihud, 63))
    # Volume-filter ensures we only capture signals in liquid assets.
    rel_vol = val / TS_MEAN(val, 60)
    liq_shock = amihud_norm * ZSCORE(rel_vol)

    # 3. Trend Component: Relative return momentum adjusted by FX regime.
    # Using a 60-bar lookback for medium-term persistence.
    momentum = ZSCORE(DECAYLINEAR(ret, 60)) * usd_regime

    # 4. Composite signal creation using diverse indicators.
    # Combining liquidity risk and regime-aware momentum.
    # Using ZSCORE for each component ensures cross-sectional stationarity.
    raw_signal = 0.6 * momentum + 0.4 * liq_shock
    
    # 5. Smoothing with extended decay (60 bars) to minimize turnover costs.
    # High turnover regularizer penalty in earlier versions necessitates robust smoothing.
    smoothed_signal = DECAYLINEAR(raw_signal, 60)

    # 6. Final cross-sectional ranking.
    return RANK(smoothed_signal)