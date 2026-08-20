from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_MEAN, ZSCORE, DELTA, TS_STD, REGBETA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for efficient cross-sectional calculation
    c = panel['close'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0, 1e-9)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Conditioning: FX-regime filter using 20-day trend, smoothed to avoid binary spikes
    usd_trend = EMA(DELTA(np.log(usdrub), 20), 40)
    usd_regime = np.tanh(usd_trend * 10.0)

    # 2. Risk-Regime Filter: Residual volatility scaling (20d) for regime-adaptive stability
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    vol_dampener = 1.0 / (TS_STD(res_ret, 20) + 1e-9)

    # 3. Liquidity: Amihud illiquidity shock interacting with lagged market return
    # This captures liquidity-sensitive regime shifts (Lead-Lag interaction)
    amihud = (ret.abs() / val).replace([np.inf, -np.inf], np.nan)
    amihud_shock = (amihud - TS_MEAN(amihud, 63)) * mkt_ret.shift(1)
    amihud_norm = ZSCORE(amihud_shock)
    
    # 4. Momentum: Slower decay-based trend to reduce churn and increase stability
    # We use DECAYLINEAR to smooth the momentum signal over 60 days
    momentum = DECAYLINEAR(res_ret, 60) * usd_regime
    
    # 5. Composite Signal: Dynamically weighted based on regime context
    # We emphasize the trend component while using liquidity shocks for cross-sectional differentiation
    raw_signal = (0.7 * ZSCORE(momentum) + 0.3 * amihud_norm) * vol_dampener
    
    # 6. Final signal construction: Ranking ensures robust ordering and reduces impact of outliers
    return RANK(raw_signal)