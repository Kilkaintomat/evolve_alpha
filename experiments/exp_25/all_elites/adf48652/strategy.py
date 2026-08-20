from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, RANK, TS_MEAN, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack necessary market data
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Parkinson Volatility: Intraday range estimate
    # Provides stable risk proxy vs close-to-close returns
    parkinson = (np.log(h / l) ** 2) / (4 * np.log(2))
    vol_smooth = EMA(parkinson, 22)

    # 2. Beta-residual return: Capture stock-specific liquidity friction
    # Prevents market-wide moves from inflating liquidity metrics
    beta = REGBETA(ret, mkt_ret, 250)
    resid_ret = ret - (beta.shift(1) * mkt_ret)

    # 3. Liquidity Friction: Amihud proxy on residual returns
    # Use residual returns to focus on asset-specific liquidity shocks
    amihud = abs(resid_ret) / (v + 1e-6)
    amihud_smooth = DECAYLINEAR(amihud, 20)

    # 4. Abnormal Volume: Liquidity shock indicator
    # DecayLinear smoothing reduces sensitivity to single-day noise
    avg_vol = TS_MEAN(v, 60)
    abn_vol = DECAYLINEAR(v / (avg_vol + 1e-6), 20)

    # 5. Composite signal synthesis
    # ZSCORE components ensure robust combination before final ranking
    # Higher friction + higher volume = higher conviction for mean-reversion
    signal_comp = ZSCORE(amihud_smooth) / (ZSCORE(vol_smooth) + 1e-9) * ZSCORE(abn_vol)

    # 6. Final Ranking: Cross-sectional projection
    # Forces uniform spacing, robust against outlier drift
    return RANK(signal_comp)