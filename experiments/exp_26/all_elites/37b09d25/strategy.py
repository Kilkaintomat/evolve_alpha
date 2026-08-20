from __future__ import annotations
import pandas as pd
from helper import EMA, ZSCORE, TS_SUM, DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market data needed for microstructure and macro analysis
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure pressure: (close-vwap) divergence, scaled by Parkinson range
    # Parkinson range provides a more robust volatility measure than simple returns
    range_vol = (high / (low + 1e-9)).rolling(20).mean()
    pressure = (c - vwap) / (c * range_vol + 1e-9)

    # 2. Macro-regime conditioning: Trend of USDRUB used to filter cross-sectional tilt
    # This captures potential flight-to-quality or FX-dependency in market participants
    usdrub_trend = (usdrub / usdrub.shift(20)) - 1

    # 3. Abnormal volume: identify liquidity shocks relative to 60d mean via rank
    # RANK normalization prevents volume spikes from dominating the entire cross-section
    avg_vol = TS_SUM(vol, 60) / 60
    abnormal_vol = RANK(vol / (avg_vol + 1e-9))

    # 4. Volume-weighted return trend
    # Using volume weighting to ensure trend conviction
    vw_ret = (ret * vol).rolling(10).mean() / (vol.rolling(10).mean() + 1e-9)

    # 5. Combined alpha mechanism
    # Blend pressure and trend, conditioned by macro trend
    z_p = ZSCORE(pressure)
    z_t = ZSCORE(vw_ret * abnormal_vol)
    factor = (-z_p + z_t) * usdrub_trend

    # 6. Apply DECAYLINEAR smoothing to reduce lag and optimize turnover
    # DECAYLINEAR provides better information decay than EMA for this strategy
    return DECAYLINEAR(factor, 20)