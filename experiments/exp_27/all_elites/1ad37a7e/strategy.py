from __future__ import annotations
import pandas as pd
from helper import RANK, TS_MEAN, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary inputs for microstructure analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    vol = panel['turnover'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. VWAP Pressure: Measures intraday execution bias
    pressure = (close / vw) - 1.0
    
    # 2. Overnight Gap: Captures information dissipation from the previous night
    gap = (close / open_p) - 1.0
    
    # 3. Relative Turnover: Robust measure of liquidity pressure
    # Using 60-day median to smooth liquidity baseline
    med_turnover = vol.rolling(60).median()
    rel_turnover = (vol / (med_turnover + 1e-9)).clip(0, 5)
    
    # Combine core signals: pressure and overnight gap
    # Applying signed power to turnover to dampen noise
    combined_signal = (pressure + 0.5 * gap) * (rel_turnover ** 0.5)
    
    # Smooth with 42-day window (approx 2 months) to reduce turnover cost
    # This balances responsiveness (from 63 days) with alpha persistence
    smoothed = combined_signal.rolling(42).mean()
    
    # 4. Lead-Lag Adjustment: Neutralize beta-sensitive residual trends
    # Estimate rolling beta and subtract residual market influence
    beta = REGBETA(ret, mkt_ret, 60)
    market_adj = beta.shift(1) * mkt_ret
    final_factor = smoothed - market_adj
    
    # Rank cross-sectionally to ensure beta-neutral book stability
    return RANK(final_factor)