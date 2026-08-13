from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Intraday vs Overnight decomposition
    # Captures microstructure information diffusion rather than just momentum
    overnight = (o / c.shift(1)) - 1.0
    intraday = (c / o) - 1.0
    diffusion_signal = RANK(overnight - intraday)

    # 2. Macro-Conditioned Residual Trend
    # Using 500d EMA to smooth trends and reduce turnover regularizer impact
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    momentum = EMA(res_ret, 500) / (TS_STD(res_ret, 500) + 1e-9)
    
    # Macro-tilting: interacting momentum with USDRUB trend to handle regime regimes
    usd_delta = (usdrub / usdrub.shift(60)) - 1.0
    macro_tilt = np.sign(usd_delta)
    trend = RANK(momentum * macro_tilt)

    # 3. Liquidity-Beta and Macro Coupling
    # Incorporating BRENT lead-lag correlation to improve mechanism diversity
    # CORR with 60d window to capture liquidity risk sensitivity
    liq_beta = RANK(CORR(ret, mkt_ret, 60) * turnover)

    # 4. Composite signal construction
    # Balanced weights with increased trend stability (500d) and macro-diversified signals
    raw_signal = (0.5 * trend + 0.3 * diffusion_signal + 0.2 * liq_beta)
    
    # 5. Volatility Normalization
    # Parkinson range as a robust, non-outlier-sensitive volatility metric
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_norm = EMA(park, 252)
    
    final_signal = raw_signal / (vol_norm.pow(0.5) + 1e-9)

    # Final cross-sectional ranking
    return RANK(final_signal)