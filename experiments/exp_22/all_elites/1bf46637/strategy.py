from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid').replace(0, np.nan)
    val = panel['value'].unstack('secid').replace(0, np.nan)
    usdrub = panel['usdrub'].unstack('secid') # Exogenous macro series

    # 1. Microstructure: Amihud illiquidity normalized by rolling median of liquidity
    # Rolling median provides a dynamic baseline for illiquidity shocks
    abs_ret = abs(adj_c.pct_change())
    illiquidity = abs_ret / (val + 1e-6)
    med_illiquidity = illiquidity.rolling(60).median() # Robust baseline
    micro_signal = -RANK(illiquidity / (med_illiquidity + 1e-9))

    # 2. Sentiment: Z-scored overnight gap capturing mean reversion
    gap = (o / c.shift(1)) - 1.0
    sentiment = ZSCORE(gap)

    # 3. Momentum: 20-day trend normalized by 20-day volatility
    # Capturing short-term persistence of trends
    ret = adj_c.pct_change()
    mom = (adj_c / adj_c.shift(20)) - 1.0
    vol = EMA(ret.pow(2), 20).pow(0.5)
    risk_mom = RANK(mom / (vol + 1e-9))

    # 4. Macro-conditioned regime tilt
    # Sign of 60-day USDRUB trend shifts the alpha exposure to regime-specific conditions
    macro_trend = np.sign(usdrub / usdrub.shift(60) - 1.0)

    # 5. Composite signal construction
    # Combined signals weighted equally; macro_trend acts as a directional guard
    raw_signal = (micro_signal + sentiment + risk_mom) * macro_trend

    # 6. Faster decay smoothing to improve responsiveness
    # 10-bar window balances turnover costs with current alpha decay horizon
    return DECAYLINEAR(raw_signal, 10)