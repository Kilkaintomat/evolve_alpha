from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Beta-residualization to isolate idiosyncratic return (improves beta-neutral book performance)
    beta = REGBETA(ret, mkt_ret, 250)
    resid_ret = ret - beta.shift(1) * mkt_ret

    # 2. VWAP-Close divergence signal (microstructure friction proxy)
    # Captures price pressure and liquidity exhaustion relative to the day's volume-weighted average
    vwap_pressure = (close / vwap) - 1

    # 3. Combine momentum (resid_ret) with microstructure signal
    # We use the product to identify stocks where both price-trend and volume-pressure align
    combined_signal = resid_ret * vwap_pressure

    # 4. Smoothing via DECAYLINEAR to lower signal turnover and enhance recency-weighting
    # A 20-bar window provides enough persistence to survive T+1 execution lag
    smoothed_signal = DECAYLINEAR(combined_signal, 20)

    # 5. Final cross-sectional ranking ensures standardization for the beta-neutral projection
    # This maintains the required rank-based input for the book simulator
    return RANK(smoothed_signal)