from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core fields for cross-sectional and time-series operations
    c = panel["close"].unstack("secid")
    o = panel["open"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    val = panel["value"].unstack("secid")
    dy = panel["div_yield"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid").iloc[:, 0] # Series for REGBETA/mul
    v = panel["volume"].unstack("secid")

    # 1. Faster Idiosyncratic Momentum [residualization_tuning]
    # Reduced window to 60 bars (6 trading days) to capture faster regime shifts
    # Removed SHIFT(1) from beta to use contemporaneous market exposure adjustment
    beta = REGBETA(ret, mkt_ret, 60)
    idio_ret = ret.sub(beta.mul(mkt_ret, axis=0), axis=0)
    # Use TS_RANK for non-Gaussian tails as suggested by [operator_diversification]
    idio_comp = ZSCORE(TS_RANK(idio_ret, 20))

    # 2. Conviction-Gated Illiquidity Premium [new_mechanism]
    # Captures residuals scaled by ruble turnover, gated by turnover acceleration
    # Normalizing volume by its long-term average to find true shocks
    rel_conviction = val / (TS_MEAN(val, 500) + 1e-6)
    illiq = ABS(idio_ret) / (val + 1e-6)
    # Only count illiquidity signals when turnover is above its long-term average
    illiq_signal = ZSCORE(TS_MEAN(illiq, 10)) * GREATER(rel_conviction, 1.0)

    # 3. Volume-Weighted Intraday Reversal [reversal_logic]
    # Measures skew relative to VWAP, weighted by volume delta for exhaustion
    intra_skew = (h + l - 2 * vwap) / (h - l + 1e-6)
    vol_accel = ZSCORE(DELTA(LOG(v + 1.0), 1))
    # Short 5-bar window for faster decay in hourly reversal signals
    skew_signal = ZSCORE(TS_MEAN(intra_skew * vol_accel, 5))

    # 4. Overnight Discovery with Volatility Normalization
    # Normalizing gaps by 2-day volatility to find significant surprises
    overnight_ret = (o / SHIFT(c, 10)) - 1.0
    vol_2d = TS_STD(ret, 20)
    gap_signal = ZSCORE(overnight_ret / (vol_2d + 1e-6))

    # 5. Value Anchor [new_mechanism_search]
    # Slow moving fundamental anchor to provide a baseline floor
    value_anchor = ZSCORE(EMA(dy, 250))

    # 6. Composite Alpha Synthesis [weight_optimization]
    # Combine all components after Z-scoring each to ensure equal contribution scaling
    # Weights favor the higher-conviction gap and idiosyncratic components
    composite = (
        1.2 * idio_comp + 
        0.8 * ZSCORE(illiq_signal) + 
        0.7 * skew_signal + 
        1.0 * gap_signal + 
        0.4 * value_anchor
    )

    # 7. Optimized Smoothing for B2 Turnover Control
    # SMA_CN window reduced to 40 bars (4 days) to fix [signal_over_smoothing]
    # m=2 provides recursive smoothing for better persistence in the top/bottom 3
    smoothed_signal = SMA_CN(composite, 40, 2)

    # 8. Post-Smoothing Tail Polarization [signal_polarization]
    # Use power of 3.0 to maximize conviction for the narrow B2 tail selection
    final_signal = SIGNEDPOWER(smoothed_signal, 3.0)

    # Final cross-sectional rank for B2 membership selection
    return RANK(final_signal)