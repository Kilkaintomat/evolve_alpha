from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and macro indicators
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].groupby(level='begin').first()

    # Calculate Microstructure Divergence: VWAP vs Close pressure
    # Normalizing by Parkinson range (H/L) makes the signal volatility-invariant
    parkinson = (h / l).rolling(20).mean()
    raw_signal = ((vw / c) - 1.0) / (parkinson + 1e-6)

    # Macro-Conditioning: FX trend interaction
    # USDRUB 60-bar mean trend signals shifts in systemic liquidity
    fx_trend = usdrub.rolling(60).mean().pct_change(20).reindex(c.index, axis=0)
    macro_signal = raw_signal.mul(fx_trend, axis=0)

    # Market Neutralization: Residualize against market beta
    # Lagged beta ensures no forward-looking bias during execution
    beta = REGBETA(ret, mkt, 250)
    residual = macro_signal - (beta.shift(1) * mkt)

    # Temporal Smoothing: DECAYLINEAR reduces signal churn
    # Enforces lower turnover compared to EMA, preserving capital against execution costs
    final_signal = DECAYLINEAR(residual, 60)

    return final_signal