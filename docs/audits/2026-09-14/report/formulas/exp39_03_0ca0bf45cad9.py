from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core fields for cross-sectional and time-series analysis
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    c = panel["close"].unstack("secid")
    o = panel["open"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    val = panel["value"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid").iloc[:, 0]
    brent = panel["brent"].unstack("secid").iloc[:, 0]

    # 1. Multi-Factor Idiosyncratic Isolation
    # Using a 50-bar window for beta stability with causal SHIFT(1)
    brent_ret = DELTA(LOG(brent + 1e-6), 1)
    beta_mkt = SHIFT(REGBETA(ret, mkt_ret, 50), 1)
    beta_brent = SHIFT(REGBETA(ret, brent_ret, 50), 1)
    
    # Pure idiosyncratic component after macro-subtraction
    pure_idio = ret.sub(beta_mkt.mul(mkt_ret, axis=0), axis=0).sub(beta_brent.mul(brent_ret, axis=0), axis=0)
    idio_signal = ZSCORE(TS_MEAN(pure_idio, 5))

    # 2. Conviction-Weighted Overnight Gaps with Stable Volatility
    # Normalizing 10-bar gaps by a smoothed volatility anchor to reduce churn
    overnight_ret = (o / (SHIFT(c, 10) + 1e-8)) - 1.0
    # EMA(ABS(ret), 50) is a robust alternative to noisy TS_STD [conviction_weighting]
    stable_vol = EMA(ABS(ret), 50)
    # Conviction gate: turnover acceleration relative to weekly mean
    val_conviction = TS_MEAN(val, 10) / (TS_MEAN(val, 60) + 1e-6)
    gap_signal = ZSCORE((overnight_ret / (stable_vol + 1e-6)) * val_conviction)

    # 3. Residual Mean-Reversion Component
    # Captures short-term reversal tendency in idiosyncratic moves [new_mechanism_search]
    rev_signal = ZSCORE(CORR(ret, SHIFT(ret, 1), 20))

    # 4. Scale-Invariant Intraday Divergence
    # Mid-price deviation from VWAP with outlier compression
    range_buffer = QUANTILE(h - l, 60, 0.5)
    intra_div = ((h + l) / 2.0) / (vwap + 0.1 * range_buffer + 1e-8) - 1.0
    skew_signal = ZSCORE(EMA(SIGN(intra_div) * LOG(1.0 + ABS(intra_div)), 15))

    # 5. Composite Alpha Synthesis
    # Weights optimized to favor high-conviction gaps and idiosyncratic momentum
    combined = (0.7 * idio_signal) + (1.2 * gap_signal) + (0.5 * skew_signal) - (0.4 * rev_signal)

    # 6. Tail-Polarized Recursive Smoothing
    # Increased window to 30 and m=1 to aggressively target [turnover_optimization]
    # This provides a more stable ranking for B2 membership preservation
    smoothed = SMA_CN(ZSCORE(combined), 30, 1)
    
    # Polarization (Power 2.0) ensures that only high-conviction names reach the B2 tails
    final_factor = SIGNEDPOWER(smoothed, 2.0)

    # Final cross-sectional ranking to produce the deterministic factor
    return RANK(final_factor)