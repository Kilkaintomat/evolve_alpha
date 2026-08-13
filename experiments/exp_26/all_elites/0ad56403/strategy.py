from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, LOG, TS_MEAN, RANK, REGBETA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for vectorization
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    value = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Amihud Liquidity Factor (absolute return / trading value)
    # Normalizes price moves by liquidity to highlight information-driven vs liquidity-driven flow
    amihud = abs(ret) / (value + 1e-6)
    liq_gate = 1.0 / (1.0 + RANK(TS_MEAN(amihud, 20)))

    # 2. Vol-of-Vol using Parkinson Range
    # Monitors regime shifts by tracking the trend of the Parkinson range
    parkinson = np.log(high / (low + 1e-9))**2
    parkinson_vol = EMA(parkinson, 20)
    vol_of_vol = EMA(parkinson_vol.diff(), 20).abs()
    regime_gate = 1.0 / (1.0 + vol_of_vol)

    # 3. Microstructure Pressure (Mean Reversion)
    # Decayed to 60 days to reduce high-frequency churn and improve signal persistence
    pressure = (close / (vwap + 1e-9)) - 1.0
    smoothed_pressure = DECAYLINEAR(pressure, 60)

    # 4. Composite Alpha generation
    # Combined signals weighted by liquidity and regime adaptation
    raw_signal = (-smoothed_pressure) * liq_gate * regime_gate

    # 5. Market Neutralization
    # Re-normalize using REGBETA to strip sector/market bias post-signal synthesis
    beta = REGBETA(ret, mkt, 60)
    resid_alpha = raw_signal - (beta.shift(1) * mkt)

    # 6. Final cross-sectional ZSCORE to stabilize ranking
    return ZSCORE(resid_alpha)