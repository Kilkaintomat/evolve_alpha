from __future__ import annotations
import pandas as pd
from helper import EMA, CORR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # c: close price, v: volume, val: ruble turnover, usdrub: exogenous FX
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')

    # 1. VWAP-Close Pressure Mechanism
    # VWAP relative to close measures intraday execution pressure. 
    # Negative values indicate price pushed up from average, often signaling exhaustion.
    vwap_pressure = -(c - vwap) / (c + 1e-9)

    # 2. Macro-Conditioned Tilt
    # Correlation of stock returns with USDRUB captures FX sensitivity regime.
    # Using 40-day window to capture stable macro-linkage.
    ret = c.pct_change(1)
    fx_ret = fx.pct_change(1)
    macro_tilt = CORR(ret, fx_ret, 40)

    # 3. Combine signals and apply smoothing
    # Rank the pressure component so it is cross-sectionally stable.
    # EMA smoothing (20-day) reduces churn (autocorr improvement).
    raw_signal = RANK(vwap_pressure) + RANK(macro_tilt)
    smoothed_signal = EMA(raw_signal, 20)

    # Return final ranking as factor
    return RANK(smoothed_signal)