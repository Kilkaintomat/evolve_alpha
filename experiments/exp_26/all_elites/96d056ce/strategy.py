from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, ZSCORE, TS_STD, DECAYLINEAR, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-section operations
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turn = panel['turnover'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Microstructure: VWAP-Close divergence scaled by relative turnover
    # Captures liquidity imbalance, adjusted for turnover to filter out transient noise
    vwap_pressure = RANK(-(c - vw) / (c + 1e-9)) * RANK(turn)

    # 2. Residual Momentum: Trend adjusted for market regimes
    # Long-term decay-linear window (250 days) ensures persistence for beta-neutral books
    trend = DECAYLINEAR(ret, 250)
    regime_mod = 1.0 / (1.0 + EMA(TS_STD(mkt, 60), 250))
    mom = RANK(trend * regime_mod)

    # 3. Microstructure Friction: Simplified Corwin-Schultz proxy
    # Measures transaction cost frictions to identify undervalued/mispriced liquidity
    hl_ratio = (np.log(h / (l + 1e-9)))**2
    spread = hl_ratio.rolling(20).mean()
    friction = RANK(spread) * RANK(1.0 / (turn + 1e-9))

    # 4. Ensemble components via ZSCORE to maintain consistent distribution
    # Prevents high-vol components from dominating the combined factor ranking
    raw_factor = ZSCORE(vwap_pressure) + ZSCORE(mom) + ZSCORE(friction)

    # 5. Final persistence filter
    # Applying strong decay ensures the model captures long-term structural anomalies
    # and minimizes annual turnover to meet the target <10x cost constraint
    return DECAYLINEAR(raw_factor, 250)