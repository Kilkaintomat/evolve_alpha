from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives to wide format for cross-sectional processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Residual Momentum: Beta-neutral trend with 252d lookback for stability
    # Residualizing against mkt_ret reduces market-beta exposure (policy_bias_optimization)
    beta = REGBETA(ret, mkt, 252).shift(1)
    res_ret = ret - beta * mkt
    trend = EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9)

    # 2. Institutional Activity Proxy: Alpha#35 mechanism modification
    # Incorporating volume-weighted range dynamics to capture microstructure anomalies
    v_rank = TS_RANK(vol, 64)
    range_rank = TS_RANK((close + high) - low, 32)
    micro_anomaly = v_rank * (1.0 - range_rank)

    # 3. Overnight Gap Component: Introduce source of residual return variance
    # Captures risk premiums not reflected in close-to-close returns
    open_p = panel['open'].unstack('secid')
    gap = (open_p / close.shift(1)) - 1.0

    # 4. Composite Signal Construction: ZSCORE used to neutralize cross-sectional scales
    # Smoothing entry/exit via continuous signals rather than hard filters (strategy_mutation)
    raw = (0.5 * ZSCORE(trend) + 0.3 * ZSCORE(micro_anomaly) - 0.2 * ZSCORE(gap))

    # 5. Volatility Scaling: Dampen influence of high-volatility, low-conviction regimes
    # Using EMA of trend stability to keep autocorrelation high (turnover_reduction)
    vol_dampener = EMA(TS_STD(res_ret, 64), 126)
    final_signal = raw / (vol_dampener + 1e-9)

    # 6. Final Cross-Sectional Ranking
    return RANK(final_signal)