from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core fields for cross-sectional processing
    # Using adj_close for total return and value for conviction weighting
    c = panel["close"].unstack("secid")
    o = panel["open"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    val = panel["value"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid").iloc[:, 0] # Series for REGBETA/mul

    # 1. Causal Idiosyncratic Isolation
    # Increasing window to 250 bars (approx 1 month) for stable beta (Insight [residualization_tuning])
    # SHIFT(1) ensures the beta is known before the bar's return
    beta = SHIFT(REGBETA(ret, mkt_ret, 250), 1)
    idio_ret = ret.sub(beta.mul(mkt_ret, axis=0), axis=0)
    # Capturing short-term idiosyncratic momentum normalized by its own volatility
    idio_signal = ZSCORE(TS_MEAN(idio_ret, 10) / (TS_STD(idio_ret, 20) + 1e-6))

    # 2. Volume-Weighted Overnight Gaps
    # Capturing overnight moves (10 bars = 1 day) normalized by trailing volatility
    overnight_ret = (o / SHIFT(c, 10)) - 1.0
    vol_2d = TS_STD(ret, 20)
    # Weighting the gap by relative ruble turnover (conviction filter)
    val_conviction = TS_MEAN(val, 10) / (TS_MEAN(val, 60) + 1e-6)
    gap_signal = ZSCORE((overnight_ret / (vol_2d + 1e-6)) * val_conviction)

    # 3. Microstructure Skew Reversal
    # Captures where VWAP sits in the High-Low range; near Low implies support
    # EMA(20) provides a balance between reactivity and stability
    intra_skew = (h + l - 2 * vwap) / (h - l + 1e-8)
    intra_signal = ZSCORE(EMA(intra_skew, 20))

    # 4. Composite Alpha Synthesis with Volatility Scaling
    # Combining components with weights leaning toward gap and skew
    # Scaling the composite by inverse volatility to deleverage in chaotic hours (Insight [new_mechanism_volatility])
    raw_composite = (0.5 * idio_signal + 1.2 * gap_signal + 0.8 * intra_signal)
    vol_scaling = 1.0 / (TS_STD(ret, 20) + 1e-6)
    composite = ZSCORE(raw_composite * vol_scaling)

    # 5. Tail Polarization for B2 membership
    # Increasing power to 3.0 to emphasize high-conviction tails (Insight [tail_optimization])
    polarized_signal = SIGNEDPOWER(composite, 3.0)

    # 6. Optimized Smoothing for Churn Control
    # Reduced window to 15 bars to align with 16.4-bar IC decay (Insight [signal_decay_misalignment])
    # SMA_CN with m=2 provides a stable recursive filter to keep turnover managed
    final_alpha = SMA_CN(polarized_signal, 15, 2)

    # Final cross-sectional normalization for the B2 engine
    return RANK(final_alpha)