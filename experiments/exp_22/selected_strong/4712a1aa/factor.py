from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives; using USDRUB to capture FX-risk regime interactions
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Using raw rank to capture microstructure dispersion effectively
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(hl_ratio)

    # 2. Dynamic Volatility: Parkinson range stability
    # 20/126 EMA baseline captures medium-term volatility cycles
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term = EMA(park, 20) / (EMA(park, 126) + 1e-9)

    # 3. Macro-Conditioned Residual Trend
    # Scaling residual trend by FX-regime trend to improve decoupling from equity momentum
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    fx_trend = EMA(usdrub.pct_change(20), 20)
    trend = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9)) * (1.0 + fx_trend)

    # 4. Lottery Effect: Penalty for speculative bubbles (126d window)
    # Suppress speculative junk using a longer horizon for stability
    lottery = RANK(TS_MAX(ret, 126))

    # 5. Vol-Volume Interaction: Style diversification with 60-day turnover baseline
    vol_int = RANK(TS_STD(ret, 20) * (vol / TS_MEAN(vol, 60)))

    # 6. Composite Signal construction
    # Weights optimized to balance residual trend and liquidity friction
    raw_signal = (0.45 * trend + 0.25 * vol_int - 0.2 * cs_spread - 0.1 * lottery) * (1.0 / (vol_term.pow(0.5) + 1e-9))

    # 7. Smoothing for turnover reduction
    # DECAYLINEAR(40) enforces rank persistence without individual component smoothing
    return RANK(DECAYLINEAR(raw_signal, 40))