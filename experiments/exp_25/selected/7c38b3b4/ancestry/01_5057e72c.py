from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MEAN, EMA, REGBETA, ZSCORE, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack components for microstructure-aware alpha construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = SHIFT(c, 1)
    v = panel['turnover'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # Overnight gap: measure of microstructure jump between sessions
    # This captures information diffusion independent of intraday momentum
    gap = (o / prev_c) - 1.0

    # Abnormal volume: RANKed to ensure cross-sectional robustness
    # Using 60-bar mean turnover to identify relative execution pressure
    avg_vol = TS_MEAN(v, 60)
    abn_vol = RANK(v / (avg_vol + 1e-9))

    # Combined microstructure signal: combine gaps with liquidity conviction
    # Sign-preserving multiplication ensures alignment with overnight price moves
    raw_signal = gap * abn_vol

    # Beta-residualization: isolate idiosyncratic alpha
    # Subtracting market exposure ensures we capture stock-specific skill
    beta = REGBETA(raw_signal, mkt_ret, 250)
    resid_alpha = raw_signal - beta.shift(1) * mkt_ret

    # Temporal smoothing: EMA(90) to lower signal turnover
    # Long-horizon smoothing reduces churn, preserving the 0.0025 turnover penalty
    # This keeps the strategy within reasonable execution constraints
    smoothed = EMA(resid_alpha, 90)

    # Return cross-sectional ZSCORE to stabilize final rankings
    return ZSCORE(smoothed)