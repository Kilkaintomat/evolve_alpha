from __future__ import annotations

import pandas as pd

import numpy as np

from helper import *


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core fields for cross-sectional processing
    # Using adj_close for total return and ruble value for conviction weighting
    c = panel["close"].unstack("secid")
    o = panel["open"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    val = panel["value"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")

    # 1. Causal Idiosyncratic Residualization
    # Correcting [signal_neutralization] by shifting beta to ensure no lookahead
    # Using a 60-bar (6 day) window for stable beta estimation
    beta = SHIFT(REGBETA(ret, mkt_ret, 60), 1)
    idio_ret = ret.sub(beta.mul(mkt_ret, axis=0), axis=0)
    # Capturing short-term idiosyncratic momentum (one trading day)
    idio_mom = TS_MEAN(idio_ret, 10)

    # 2. Volume-Weighted Overnight Gaps
    # Capturing overnight moves normalized by trailing daily volatility
    overnight_ret = (o / SHIFT(c, 10)) - 1.0
    vol_2d = TS_STD(ret, 20)
    # Weighting the gap by recent ruble value relative to weekly average (Insight [new_mechanism])
    val_conviction = TS_MEAN(val, 10) / (TS_MEAN(val, 50) + 1e-6)
    gap_signal = ZSCORE((overnight_ret / (vol_2d + 1e-6)) * val_conviction)

    # 3. Intraday Skew Reversal
    # Position of VWAP relative to high-low range; VWAP near Low implies support
    intra_skew = (h + l - 2 * vwap) / (h - l + 1e-8)
    intra_signal = ZSCORE(EMA(intra_skew, 10))

    # 4. Composite Alpha Synthesis
    # Combining momentum, gap, and reversal components with equal Z-score weights
    composite = ZSCORE(idio_mom) + 0.8 * gap_signal + 0.5 * intra_signal

    # 5. Tail Polarization for B2 membership
    # Increasing power to 2.0 to highlight high-conviction tails (Insight [tail_optimization])
    polarized_signal = SIGNEDPOWER(composite, 2.0)

    # 6. Optimized Smoothing for Churn Control
    # Reduced window to 45 bars to match IC decay while keeping turnover low (Insight [turnover_regularization])
    # SMA_CN with m=2 provides a stable recursive filter
    final_alpha = SMA_CN(polarized_signal, 45, 2)

    # Final cross-sectional normalization for the decisão engine
    return RANK(final_alpha)