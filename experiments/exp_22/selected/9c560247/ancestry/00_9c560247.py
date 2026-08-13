from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Extended 252d EMA for signal persistence and reduced drift
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 252))

    # 2. Dynamic Volatility: Parkinson range stability
    # 252d normalization dampens volatile regime shifts
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term = EMA(park, 20) / (EMA(park, 252) + 1e-9)

    # 3. Residual Trend: Beta-neutral momentum using 126-day window
    beta = REGBETA(ret, mkt_ret, 126).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9))

    # 4. VWAP Deviation as institutional pressure proxy
    vwap_dev = RANK(c / vwap.replace(0, np.nan) - 1.0)

    # 5. Continuous Trend Strength replaces binary abs_mom filter
    # Smoother transition reduces rank volatility and turnover
    trend_strength = RANK(EMA(ret, 252) / (TS_STD(ret, 252) + 1e-9))

    # 6. Liquidity-Beta interaction
    # Captures liquidity risk premium sensitive to market return correlation
    liq_beta = RANK(CORR(ret, mkt_ret, 60) * turnover)

    # 7. Composite Signal construction
    # Weighted to prioritize momentum stability and liquidity risk
    raw_signal = (0.3 * trend + 0.2 * trend_strength - 0.2 * cs_spread - 0.2 * vwap_dev + 0.1 * liq_beta)
    
    # Final scaling to prevent outlier dominance and maintain volatility consistency
    final_signal = raw_signal / (vol_term.pow(0.5) + 1e-9)

    # Final cross-sectional ranking
    return RANK(final_signal)