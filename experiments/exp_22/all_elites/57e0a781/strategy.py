from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 10))

    # 2. Dynamic Volatility Term Structure: Parkinson range volatility ratio
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term_struct = EMA(park, 10).div(EMA(park, 60) + 1e-9)

    # 3. Residual Trend Component: Normalized by rolling volatility
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    # Add decay-weighted performance consistency to capture regime-persistence
    consistency = res_ret.ewm(halflife=126).mean().rolling(252).mean()
    trend_signal = RANK(EMA(res_ret, 40) / (TS_STD(res_ret, 40) + 1e-9) * np.sign(consistency + 1e-9))

    # 4. Lottery Effect Penalty: Recent max returns to filter volatile junk
    lottery_penalty = RANK(TS_MAX(ret, 5))

    # 5. Volatility-Volume interaction to diversify style
    vol_vol_int = RANK(TS_STD(ret, 20) * (vol / TS_MEAN(vol, 60).replace(0, 1e-9)))

    # 6. Macro-Conditional Tilt: USDRUB trend influence
    usd_trend = np.sign(TS_MEAN(DELTA(np.log(usdrub), 1), 60))
    
    # 7. Composite construction: combine signals with dynamic filtering
    # Weight factors are balanced to maintain style neutrality and optimize risk-adjusted returns
    raw_signal = usd_trend * (0.3 * trend_signal + 0.2 * vol_vol_int - 0.2 * cs_spread - 0.3 * lottery_penalty) * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))

    # 8. Smoothing: Adjusted EMA window to 12 days to balance responsiveness vs turnover
    # This provides a more stable information horizon than the previous 8-bar window
    return RANK(EMA(raw_signal, 12))