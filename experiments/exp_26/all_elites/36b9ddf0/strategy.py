from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, RANK, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector operations across secid
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    prev_close = close.shift(1)

    # 1. Overnight Gap: Captures news-driven drift separate from the intraday trend
    gap = (open_p / (prev_close + 1e-9)) - 1.0

    # 2. Price Pressure: Intraday exhaustion signal
    price_pressure = (close / (vwap + 1e-9)) - 1.0

    # 3. Liquidity Shocks: Deviation of volume to turnover ratio
    # Captures microstructure frictions without the lag of long-window correlations
    vol_turnover_ratio = vol / (turnover + 1e-9)
    liq_shock = vol_turnover_ratio / EMA(vol_turnover_ratio, 20) - 1.0

    # 4. Parkinson Volatility Gate: EWMA based for faster responsiveness
    # Scaling the signal by inverse volatility prevents over-allocating in high-vol regimes
    parkinson_vol = ((np.log(high / (low + 1e-9)))**2) / (4 * np.log(2))
    vol_gate = 1.0 / (1.0 + EMA(parkinson_vol, 20))

    # 5. Composite Signal: Combining reversal, gap, and liquidity shocks
    # Multiplicative interaction acts as a structural gate for signal quality
    raw_signal = -(price_pressure + gap) * liq_shock * vol_gate

    # 6. Beta-Neutralization: Residualize to isolate idiosyncratic alpha from market exposure
    beta = REGBETA(ret, mkt_ret, 60)
    neutral_signal = raw_signal - (beta.shift(1) * mkt_ret)

    # 7. Smoothing and Rank: EWMA(40) to reduce signal turnover/costs
    # RANK ensures cross-sectional stationarity for the beta-neutral projection
    smoothed = EMA(neutral_signal, 40)
    return RANK(smoothed)