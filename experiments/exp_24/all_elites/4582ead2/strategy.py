from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MAX, REGBETA, EMA, TS_STD, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: VWAP divergence (execution efficiency proxy)
    pressure = ZSCORE((c - vwap) / (c + 1e-9))

    # 2. Microstructure: Corwin-Schultz spread (20-day) for friction
    hl_ratio = np.log(high / (low + 1e-9)) ** 2
    cs_spread = hl_ratio.rolling(20).mean()

    # 3. Path Quality: Distance to 252-day high
    dist_high = (c / (TS_MAX(c, 252) + 1e-9)) - 1.0

    # 4. Macro Regime: USDRUB trend as dynamic multiplier
    # Indicates FX-driven market regime
    usdrub_trend = usdrub / EMA(usdrub, 252) - 1.0

    # 5. Market Regime: Smoother transition filter
    mkt_ema_fast = EMA(mkt_ret, 60)
    mkt_ema_slow = EMA(mkt_ret, 252)
    regime_filter = np.tanh(2 * (mkt_ema_fast - mkt_ema_slow))

    # 6. Alpha construction
    # Combining VWAP pressure and momentum, penalized by liquidity friction
    raw_signal = 0.3 * pressure + 0.3 * dist_high - 0.4 * RANK(cs_spread)
    
    # 7. Beta-neutralization with longer window to reduce noise
    beta = REGBETA(raw_signal, mkt_ret, 126)
    alpha_signal = raw_signal - (beta.shift(1) * mkt_ret)
    
    # 8. Apply regime and macro filter
    final_signal = alpha_signal * regime_filter * (1.0 + usdrub_trend)

    # 9. Optimized Smoothing: Reduced to 60 for better responsiveness
    final_alpha = DECAYLINEAR(final_signal, 60)

    return RANK(final_alpha)