from __future__ import annotations
import pandas as pd
from helper import TS_CORR, RANK, EMA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract input components unstacked to wide format
    # ret: daily total return
    # mkt_ret: market return for residualization
    # volume: raw trading volume
    r = panel["ret"].unstack("secid")
    mkt = panel["mkt_ret"].unstack("secid")
    v = panel["volume"].unstack("secid")
    
    # Calculate beta-residual return: r - beta * mkt
    # We simplify the residualization by focusing on the correlation between 
    # volume and the deviation of stock returns from market returns.
    resid_ret = r - mkt
    
    # Identify microstructure divergence using 20-day rank correlation
    # between volume and market-adjusted returns.
    # High rank correlation indicates informed accumulation/distribution.
    raw_signal = TS_CORR(RANK(v), RANK(resid_ret), 20)
    
    # Apply EMA smoothing to reduce signal turnover (addressing excessive churn).
    # Using a 5-day half-life for persistence without losing reaction speed.
    smoothed = EMA(raw_signal, 5)
    
    # Rank the signal cross-sectionally to ensure it is a robust ranking factor.
    # This also helps normalize the distribution for the long-only engine.
    return RANK(smoothed)