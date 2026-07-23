from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, SHIFT, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data fields for calculation
    adj_close = panel['adj_close'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # Calculate log returns for stable trend estimation
    ret = adj_close / SHIFT(adj_close, 1) - 1.0
    
    # Beta-neutralize returns to capture idiosyncratic strength
    beta = REGBETA(ret, mkt_ret, 60)
    resid_ret = ret - beta.shift(1) * mkt_ret

    # Calculate 20-day USDRUB volatility as a regime-switching macro signal
    usdrub_vol = (usdrub / SHIFT(usdrub, 1) - 1.0).abs().rolling(20).mean()
    # Sign the factor based on the macro trend to adapt to regime shifts
    macro_tilt = (usdrub_vol > usdrub_vol.rolling(60).mean()).astype(float) * 2.0 - 1.0

    # Volume-weighted trend signal to ensure price moves are backed by activity
    vol_weight = volume / volume.rolling(60).mean()
    # Use 60-day window for smoother, yet more responsive trend tracking
    trend = EMA(resid_ret * vol_weight, 60)

    # Combine trend and macro tilt, then normalize cross-sectionally
    # Using ZSCORE instead of RANK to keep relative strength signal more stable
    raw_signal = trend * macro_tilt
    
    return ZSCORE(raw_signal)