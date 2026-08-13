from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    # Unstacking ensures clean alignment for vectorized operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Captured with EMA(20) to smooth noise while retaining microstructure anomalies
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 20))

    # 2. Dynamic Volatility: Parkinson range ratio
    # Normalizing by 126d baseline captures regime-based volatility cycles
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term = EMA(park, 20) / (EMA(park, 126) + 1e-9)

    # 3. Residual Trend: Beta-neutralized momentum
    # Longer lookback (126d) stabilizes the rank and reduces portfolio churn
    beta = REGBETA(ret, mkt_ret, 126).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9))

    # 4. Overnight component: Gap signal
    # Provides orthogonal information relative to standard intraday momentum
    gap = (o / c.shift(1)) - 1.0
    gap_signal = RANK(EMA(gap, 20)) * RANK(vol / TS_MEAN(vol, 60).replace(0, 1e-9))

    # 5. Regime filter: Short-term market volatility adjustment
    # Dampens the signal when the broader market environment is unstable
    mkt_vol = TS_STD(mkt_ret, 20)
    regime_filter = 1.0 / (np.log(1.0 + mkt_vol) + 1.0)

    # 6. Composite Signal construction
    # Weights balanced for style diversification and turnover regularization
    # Using log-scaling for vol_term avoids over-penalizing volatile assets
    raw_signal = (
        0.35 * trend + 
        0.25 * gap_signal - 
        0.20 * cs_spread
    ) * regime_filter / (np.log(1.0 + vol_term) + 1.0)

    # 7. Final ranking provides cross-sectional factor
    # Rank ensures neutral signal distribution across the cross-section
    return RANK(raw_signal)