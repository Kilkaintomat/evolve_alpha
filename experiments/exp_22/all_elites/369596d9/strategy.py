from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DELTA, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Conditioning: Smoothed USDRUB regime.
    # Reduced multiplier to 2.0 to dampen regime noise while maintaining adaptive exposure.
    usd_smooth = EMA(DELTA(np.log(usdrub), 1), 60)
    usd_regime = np.tanh(usd_smooth * 2.0)

    # 2. Dynamic Volatility: Parkinson relative stability.
    # Numerator window updated to 60d for smoother volatility-adjusted factor.
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term = EMA(park, 60) / (EMA(park, 500) + 1e-9)

    # 3. Residual Trend: Beta-neutral momentum with 500d window.
    # Longer lookback promotes rank stability and reduces churn.
    beta = REGBETA(ret, mkt_ret, 500).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = EMA(res_ret, 500) / (TS_STD(res_ret, 500) + 1e-9)

    # 4. Lead-Lag mechanism: Capturing spillover effects.
    # Measures sensitivity to lagged market moves to identify lead-lag relationships.
    lead_lag = CORR(ret, mkt_ret.shift(1), 60)

    # 5. Microstructure: Mean-reversion pressure proxy.
    # Replaced noisy vwap_dev with rank-based pressure measure.
    price_rank = RANK(c.rolling(20).mean())
    vwap_rank = RANK(panel['vwap'].unstack('secid').rolling(20).mean())
    liquidity_factor = price_rank - vwap_rank

    # 6. Composite Signal construction: Combining trend, macro, and lead-lag.
    # Weights rebalanced to favor liquidity friction and lead-lag dynamics.
    raw_signal = (0.3 * trend + 0.4 * lead_lag + 0.3 * liquidity_factor) * usd_regime
    final_signal = raw_signal / (vol_term.pow(0.5) + 1e-9)

    # 7. Final cross-sectional ranking
    # Ensures uniform signal distribution across the universe
    return RANK(final_signal)