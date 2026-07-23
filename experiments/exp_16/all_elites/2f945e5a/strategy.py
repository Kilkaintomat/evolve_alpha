from __future__ import annotations
import pandas as pd
from helper import REGBETA, EMA, ZSCORE, TS_CORR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Isolate idiosyncratic return (beta-neutral) using 63 bars
    # Beta-neutralization removes market noise from the momentum signal
    beta = REGBETA(ret, mkt_ret, 63)
    resid_ret = ret - beta.shift(1) * mkt_ret

    # 2. Volatility normalization (1/std)
    # Normalizing by residual volatility penalizes noisy names and stabilizes the compounding effect
    resid_vol = TS_STD(resid_ret, 63)
    vol_adj_resid = resid_ret / (resid_vol + 1e-12)

    # 3. Microstructure confirmation via price-volume divergence
    # Correlation between returns and turnover validates the trend with institutional conviction
    pv_divergence = TS_CORR(ret, turnover, 63)

    # 4. Composite signal construction
    # Multiplicative interaction between vol-adjusted alpha and volume-validated trend
    raw_factor = vol_adj_resid * pv_divergence

    # 5. Smooth the signal using a 252-bar EMA to improve rank stability
    # Extended window drastically reduces turnover penalty to satisfy the <10x target
    smoothed_signal = EMA(raw_factor, 252)

    # 6. Impute NaNs with zero (neutral factor value) to maintain causality
    # Filling with 0 avoids introducing synthetic rank bias from cross-sectional means
    smoothed_signal = smoothed_signal.fillna(0)

    # 7. Apply ZSCORE for cross-sectional ranking suitability
    # Standardizing makes the signal robust for top-K selection in the harness
    return ZSCORE(smoothed_signal)