from __future__ import annotations
import pandas as pd
from helper import REGBETA, RANK, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary price, volume, and context data for alpha computation
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Beta-residualization: Isolate idiosyncratic momentum components
    # Use 250-bar rolling beta to ensure beta neutralization is responsive to market regime shifts
    beta = REGBETA(ret, mkt_ret, 250)
    resid_ret = ret - beta.shift(1) * mkt_ret

    # 2. Microstructure Price Pressure: Normalize price deviation from VWAP by trailing volatility
    # This measures whether price is overextended relative to its recent volatility, a core microstructure anomaly
    price_pressure = (close / vwap - 1)
    vol_adj_pressure = price_pressure / (TS_STD(close, 20) + 1e-9)

    # 3. Combine idiosyncratic return with pressure for alpha signal
    # Combining these captures both trending idiosyncratic strength and mean-reversion pressure
    raw_signal = resid_ret + 0.5 * vol_adj_pressure

    # 4. Smoothing and Persistence: Use DECAYLINEAR to prioritize recent data
    # This reduces signal churn (turnover) and ensures the signal remains valid for the T+1 execution lag
    smoothed = DECAYLINEAR(raw_signal, 20)

    # 5. Final Cross-sectional Rank
    # Standardizing via rank ensures robustness for the beta-neutral long-short book construction
    return RANK(smoothed)