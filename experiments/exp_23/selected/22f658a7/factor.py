from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure friction: Corwin-Schultz spread proxy
    # Capture liquidity costs using daily high/low range
    hl_ratio = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    spread_proxy = EMA(hl_ratio, 5)

    # 2. Liquidity Alpha: Amihud illiquidity proxy
    # Measure price impact per unit of turnover to identify liquid-alpha names
    amihud = ret.abs() / (val + 1e-6)
    liq_proxy = amihud.rolling(60).median()
    
    # 3. Macro Tilt: USDRUB trend interaction
    # Captures sensitivity to currency-driven market regimes
    usd_trend = (usdrub / usdrub.shift(20) - 1.0)
    macro_tilt = usd_trend.reindex(ret.columns, axis=1) * ret
    
    # 4. Residual Momentum: 90-day adaptive decay
    # Shifted from 360d to 90d to improve signal responsiveness
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 90)
    
    # 5. Composite Alpha Signal
    # Combine momentum, liquidity costs, and macro-interaction
    raw_signal = momentum - 0.3 * RANK(spread_proxy) - 0.2 * RANK(liq_proxy) + 0.5 * ZSCORE(macro_tilt)
    
    # 6. Smooth the output to balance churn and signal fidelity
    smoothed_signal = EMA(raw_signal, 10)
    
    # 7. Final cross-sectional normalization
    return ZSCORE(smoothed_signal)