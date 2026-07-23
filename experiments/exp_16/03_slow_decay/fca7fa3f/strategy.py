from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, EMA, ZSCORE, SHIFT, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking daily metrics for cross-sectional processing
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    close = panel['close'].unstack('secid')
    opn = panel['open'].unstack('secid')
    prev_close = SHIFT(close, 1)

    # 1. Capture overnight vs intraday alpha
    # Intraday: (close - open) / open. Overnight: (open - prev_close) / prev_close
    # This captures the gap-behavior anomaly independent of market-wide beta
    intraday_ret = (close / opn) - 1.0
    overnight_ret = (opn / prev_close) - 1.0
    gap_resid = intraday_ret - overnight_ret

    # 2. Beta-residualize the intraday gap signal
    # Isolate idiosyncratic intraday performance from market beta
    beta = REGBETA(gap_resid, mkt_ret, 63)
    resid_gap = gap_resid - beta.shift(1) * mkt_ret

    # 3. Log-normalized liquidity impact (Amihud)
    # Normalizing by 90-day mean reduces outlier noise in low-volume names
    amihud = np.abs(resid_gap) / (value + 1e-12)
    norm_liq = np.log(amihud / (amihud.rolling(90).mean() + 1e-12) + 1e-12)

    # 4. Construct rank-based conviction score
    # Using RANK instead of raw values limits influence of extreme outliers
    # and stabilizes the cross-sectional distribution
    raw_signal = RANK(resid_gap) - RANK(norm_liq)

    # 5. Smooth with a 120-day EMA to ensure slow, stable alpha
    # This matches the structural requirement for persistence and lower turnover
    smoothed_factor = EMA(raw_signal, 120)

    # Return ZSCORE to maintain scale for the harness ranker
    return ZSCORE(smoothed_factor)