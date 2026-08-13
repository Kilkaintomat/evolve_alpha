from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_SUM, REGBETA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    h = panel["high"].unstack("secid")
    v = panel["volume"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")

    # 1. Beta-Residualization: Isolate idiosyncratic returns from market trends
    # This ensures the factor rewards stock-specific performance rather than beta exposure
    beta = REGBETA(ret, mkt_ret, 252)
    resid_ret = ret - beta.shift(1) * mkt_ret

    # 2. Price-Volume Interaction: Compute correlation of high-price and volume ranks
    # Increased window to 15 (from 3) to improve stability and reduce high-frequency noise
    rh = RANK(h)
    rv = RANK(v)
    corr = rh.rolling(15, min_periods=15).corr(rv, pairwise=False)

    # 3. Combine signals: Use residual return to weight the price-volume correlation
    # This forces the factor to favor high-conviction momentum stocks
    raw_alpha = RANK(corr) * RANK(resid_ret)

    # 4. Turnover Optimization: Apply EMA smoothing to the final factor ranking
    # A 10-bar EMA window reduces churn, minimizing the 0.0025 * turnover cost
    alpha_smoothed = EMA(raw_alpha, 10)

    # 5. Return cross-sectional ranks for stable portfolio sizing
    return RANK(alpha_smoothed)