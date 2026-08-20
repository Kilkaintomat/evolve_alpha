from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, SIGNEDPOWER, DELTA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    adj_c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0, 1e-6)
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Idiosyncratic Momentum: Neutralize beta on 252-day window
    # Residual returns capture idiosyncratic strength rather than market beta
    beta = REGBETA(ret, mkt_ret, 252)
    resid_ret = ret - beta.shift(1) * mkt_ret
    mom = EMA(resid_ret, 60)

    # 2. Macro Regime Gate: Trend of USDRUB as a market sentiment shifter
    # This helps condition the momentum signal on currency regimes
    usdrub_trend = (usdrub / usdrub.shift(60)) - 1.0
    regime_gate = SIGNEDPOWER(usdrub_trend, 1.0)

    # 3. Microstructure: Liquidity-weighted normalization using Amihud proxy
    # Amihud proxy (ret.abs() / value) helps penalize stocks with high cost-to-trade
    amihud = RANK(ret.abs() / val)

    # 4. Composite Alpha Construction
    # Interaction between residual momentum and macro regime gate, penalized by liquidity cost
    # We use ZSCORE for robust cross-sectional comparability
    raw_signal = (ZSCORE(mom) * regime_gate) * (1.0 - amihud)

    # 5. Smoothing: Increased to 60-day EMA to reduce churn
    # This reduces signal turnover and regularizer penalty significantly
    return EMA(raw_signal, 60)