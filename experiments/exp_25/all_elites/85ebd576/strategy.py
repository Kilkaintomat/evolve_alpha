from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_MEAN, TS_CORR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction for microstructure analysis
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Overnight Gap: Incorporate overnight information to provide signal diversity
    # Using log-return gap to handle large variations in price levels
    c_prev = SHIFT(c, 1)
    gap = np.log(o / (c_prev + 1e-9))

    # 2. Intraday Pressure: Standardized price divergence relative to VWAP
    price_pressure = (c - vwap) / (c + 1e-9)

    # 3. Microstructure Normalizer: Parkinson Volatility to filter noise
    # Using log high-low range to dampen erratic price regimes
    log_range = np.log(h / (l + 1e-9))
    parkinson_vol = (log_range ** 2) / (4.0 * np.log(2.0))

    # 4. Signed Volume-Return Correlation: Differentiate buying vs selling pressure
    # High correlation between volume and return indicates conviction
    vol_conviction = np.sign(TS_CORR(ret, v, 20))

    # 5. Abnormal Volume: Liquidity conviction filter relative to 60-day mean
    adv60 = TS_MEAN(v, 60)
    abn_vol = v / (adv60 + 1e-9)

    # 6. Combined Signal Construction
    # Integrate gap, pressure, volatility, and volume conviction
    raw_signal = (price_pressure + gap) * vol_conviction * abn_vol
    raw_signal = raw_signal / (EMA(parkinson_vol, 60) + 1e-9)

    # 7. Persistence: Optimized 30-day EMA to balance responsiveness and turnover
    # 30-day horizon is more responsive to microstructure shifts than previous 60-day window
    smoothed_alpha = EMA(raw_signal, 30)

    # 8. Cross-sectional ranking for the final signal output
    return RANK(smoothed_alpha)