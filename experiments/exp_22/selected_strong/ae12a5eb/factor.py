from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['value'].unstack('secid').replace(0, 1e-6)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Beta-Residual Momentum: 30d window for regime-responsive trend
    beta = REGBETA(ret, mkt_ret, 30).shift(1)
    res_ret = ret - beta * mkt_ret
    # Use 40d EMA for smoother momentum estimation
    momentum = EMA(res_ret, 40) / (TS_STD(res_ret, 40) + 1e-9)

    # 2. Volume-Weighted Momentum Interaction
    # Captures price momentum confirmed by relative abnormal trading volume
    rel_vol = v / TS_MEAN(v, 60)
    vw_momentum = RANK(momentum) * RANK(rel_vol)

    # 3. Gap Anomaly: Winsorized/Normalized to reduce dominance of outliers
    overnight = (o / c.shift(1) - 1.0)
    intraday = (c / o - 1.0)
    gap_anomaly = ZSCORE(overnight - intraday)

    # 4. Low-Vol Structural Tilt: Penalizing high-volatility names to improve drawdown consistency
    # Using rolling 60d volatility as a structural risk-control feature
    vol_penalty = RANK(TS_STD(ret, 60))

    # 5. Volatility Regime Scaling: Market vol dampener for systemic shocks
    # Using a faster 60d mean reference for the volatility regime
    mkt_vol = TS_STD(mkt_ret, 20)
    regime_dampener = 1.0 / (1.0 + mkt_vol / (TS_MEAN(mkt_vol, 60) + 1e-9))

    # 6. Composite Signal: Balancing momentum, gap, and vol-risk
    # Reduced reliance on liquidity shock to lower turnover and style crowding
    raw_signal = (0.6 * vw_momentum + 0.3 * gap_anomaly - 0.2 * vol_penalty) * regime_dampener

    # 7. Final Rank with expanded 45d DECAYLINEAR smoothing
    # Increased window to match IC decay horizon and reduce turnover, addressing high signal churn
    return RANK(DECAYLINEAR(raw_signal, 45))