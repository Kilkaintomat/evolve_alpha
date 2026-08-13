from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    # Unstacking ensures alignment for vectorized operations across the panel
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Tracks price impact; EMA(20) provides stable smoothing
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 20))

    # 2. Dynamic Volatility: Parkinson range scaling
    # Captures current volatility relative to longer-term regime (120d)
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term_struct = EMA(park, 20) / (EMA(park, 120) + 1e-9)

    # 3. Residual Trend: Beta-neutralized momentum (60d)
    # Normalizing by standard deviation improves signal-to-noise ratio
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))

    # 4. Amihud Liquidity-Divergence: Identifying price impact per unit volume
    # Detects liquidity shocks using 60d mean
    amihud = (ret.abs() / vol.replace(0, 1e-9))
    amihud_divergence = RANK(amihud - TS_MEAN(amihud, 60))

    # 5. Intraday Reversal: Exploiting the open-to-close price gap
    # Captures intraday mean-reversion tendencies
    intraday_rev = RANK((o - c) / c.replace(0, 1e-9))

    # 6. Macro-Conditioning: USDRUB trend to provide orthogonal style exposure
    usd_trend = RANK((usdrub / usdrub.shift(20)) - 1.0)

    # 7. Lottery-Effect Penalty: Capture sustained lottery-seeking regime
    lottery_penalty = RANK(TS_MAX(ret, 60))

    # 8. Composite construction: Rebalanced weights to incorporate macro-conditioning
    # Increased macro/liquidity weights to reduce momentum crowding
    raw_signal = (
        0.15 * trend_signal - 
        0.20 * cs_spread - 
        0.20 * amihud_divergence + 
        0.20 * intraday_rev - 
        0.05 * lottery_penalty + 
        0.20 * usd_trend
    )
    scaled_signal = raw_signal * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))

    # 9. Smoothing: Using DECAYLINEAR(5) to prioritize recent recency and minimize churn
    # Provides faster response to information than EMA(8)
    return RANK(DECAYLINEAR(scaled_signal, 5))