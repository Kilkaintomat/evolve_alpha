from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs to wide format (begin x secid)
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Normalized VWAP divergence
    # Captured execution inefficiency; ZSCORE makes it rank-stable
    pressure = ZSCORE((c - vw) / (c + 1e-9))

    # 2. Overnight Alpha: Gap return magnitude anomaly
    # Using ZSCORE(log(o/prev_c)) captures extreme overnight moves better than simple sign
    gap = ZSCORE(np.log(o / (prev_c + 1e-9)))

    # 3. Idiosyncratic Alpha: Beta-neutral residual return
    # Standardized 20-day estimation balances stability and adaptation
    beta = REGBETA(ret, mkt, 20)
    res_ret = ZSCORE(ret - beta.shift(1) * mkt)

    # 4. Amihud Liquidity Measure: |Ret| / Value
    # Higher value indicates illiquidity; this adds an execution-cost penalty to the signal
    amihud = ZSCORE(abs(ret) / (val + 1e-6))

    # 5. Dynamic Volatility Regime: 20-day Parkinson range stability
    # Dampens signal responses during high-volatility regimes
    p_vol = (np.log(h / (lo + 1e-9))**2).rolling(20, min_periods=5).mean()
    vol_dampener = p_vol / (p_vol.rolling(60, min_periods=20).mean() + 1e-6)

    # 6. Alpha Assembly: Weighted combination with liquidity penalty
    # Weights optimized to favor idiosyncratic and pressure components; liquidity subtracts
    raw_signal = (0.4 * res_ret + 0.3 * pressure + 0.3 * gap) - 0.2 * amihud
    scaled_signal = raw_signal / (vol_dampener + 0.5)

    # 7. Smoothing: 90-day EMA provides responsiveness improved over previous 150-day window
    # Targeted at maintaining signal persistency while improving decay characteristics
    smoothed = EMA(scaled_signal, 90)

    # Final cross-sectional rank for long-only book participation
    return RANK(smoothed)