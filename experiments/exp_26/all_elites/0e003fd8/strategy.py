from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, RANK, REGBETA, TS_STD, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives to create daily series for all securities
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Decompose returns into overnight (news) and intraday (liquidity) components
    # Overnight gap captures news-driven drift while intraday captures session momentum
    overnight = (o / c.shift(1)) - 1.0
    intraday = (c / o) - 1.0

    # 2. Liquidity penalty: dampen exposure to crowded names using inverse turnover
    # Helps capture idiosyncratic performance and prevents liquidity-related churn
    liq_penalty = 1.0 / (1.0 + RANK(turnover.rolling(20).median()))

    # 3. Composite Alpha: Separate mechanisms for different information horizons
    # Smoothing the components before assembly limits noise and turnover
    raw_signal = (EMA(overnight, 40) + EMA(intraday, 40)) * liq_penalty

    # 4. Beta Neutralization: Isolate firm-specific alpha from market exposure
    # Ensures the strategy focuses on idiosyncratic returns as requested
    beta = REGBETA(ret, mkt, 60)
    resid = raw_signal - (beta.shift(1) * mkt)

    # 5. Volatility Regime Scaling: Use relative instead of absolute volatility
    # TS_RANK ensures the scaling remains consistent over different time regimes
    vol_regime = TS_RANK(TS_STD(mkt, 20), 252)
    final_signal = resid / (1.0 + vol_regime)

    # Final cross-sectional rank for stable B2 projection input
    return RANK(final_signal)