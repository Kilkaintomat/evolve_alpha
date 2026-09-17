from __future__ import annotations

import pandas as pd
import numpy as np
from helper import (
    RANK,
    ZSCORE,
    EMA,
    SMA_CN,
    SHIFT,
    TS_STD,
    TS_MEAN,
    SIGNEDPOWER,
    REGRESI
)

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core fields for cross-sectional processing
    # Using adj_close for returns and value for ruble-denominated conviction
    c = panel["close"].unstack("secid")
    o = panel["open"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    val = panel["value"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")

    # 1. Market-Neutral Idiosyncratic Momentum
    # Use REGRESI to isolate stock-specific returns over a 6-day (60 bar) window
    # This addresses [strategy_mutation] to reduce market-beta noise
    idio_ret = REGRESI(ret, mkt_ret, 60)
    idio_mom = ZSCORE(TS_MEAN(idio_ret, 5))

    # 2. Scale-Invariant Intraday Divergence
    # Captures the deviation of the geometric mean of the range from VWAP
    # Based on [price_divergence] beneficial insight for mean-reversion
    intra_div = ((h * l) ** 0.5) / (vwap + 1e-6) - 1.0
    intra_signal = ZSCORE(EMA(intra_div, 10))

    # 3. Conviction-Weighted Overnight Gaps
    # Normalizing overnight gaps by trailing 2-day volatility
    overnight_ret = (o / (SHIFT(c, 10) + 1e-6)) - 1.0
    vol_2d = TS_STD(ret, 20)
    # Use ZSCORE instead of SIGNEDPOWER to preserve tail signals for B2 tail entry
    norm_gap = ZSCORE(overnight_ret / (vol_2d + 1e-6))
    
    # Sustained liquidity conviction: ruble value ratio (1-day vs 1-week)
    # ZSCORE ensures comparability across components
    rel_conviction = ZSCORE(TS_MEAN(val, 10) / (TS_MEAN(val, 60) + 1e-6))
    gap_signal = ZSCORE(norm_gap * rel_conviction)

    # 4. Composite Signal Synthesis
    # Combining idiosyncratic momentum, intraday divergence, and conviction gaps
    # Multi-component synthesis captures diverse alpha sources
    composite = 0.8 * idio_mom + 0.6 * intra_signal + 1.2 * gap_signal

    # 5. Final Regularization and Smoothing
    # Extended window to 50 bars to aggressively target [turnover_regularization]
    # SMA_CN(n, 1) provides stable recursive smoothing for hourly data
    refined_alpha = SMA_CN(composite, 50, 1)
    
    # Final cross-sectional RANK for uniform B2 membership selection
    return RANK(refined_alpha)