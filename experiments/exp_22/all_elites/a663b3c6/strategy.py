from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, ZSCORE, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    # Using unstack to convert (begin, secid) to (begin, secid) wide format
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Conditioning: Continuous USDRUB regime via tanh of smoothed trend.
    # tanh mapping allows for adaptive exposure without discrete jumps.
    usd_smooth = EMA(DELTA(np.log(usdrub), 1), 60)
    usd_regime = np.tanh(usd_smooth * 10.0)

    # 2. Dynamic Volatility: Parkinson range stability
    # 252d normalization dampens regime-based scaling better than short windows.
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term = EMA(park, 20) / (EMA(park, 252) + 1e-9)

    # 3. Residual Trend: Beta-neutral momentum using 252d window.
    # Longer lookback promotes rank stability and reduces churn.
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9)

    # 4. Continuous absolute momentum filter: SNR-based intensity.
    # Avoids hard binary switches, improving recency-weighted performance.
    abs_mom = EMA(ret, 252) / (TS_STD(ret, 252) + 1e-9)

    # 5. Microstructure: VWAP Deviation as institutional pressure proxy.
    vwap_dev = (c / vwap.replace(0, np.nan) - 1.0)

    # 6. Liquidity Interaction: Daily turnover ratio impact.
    # Captures liquidity-risk premia not represented by plain returns.
    turnover_ratio = vol / TS_MEAN(vol, 60).replace(0, 1e-9)
    liquidity_factor = RANK(vwap_dev * turnover_ratio)

    # 7. Composite Signal construction: Combining trend, macro, and liquidity.
    # Non-linear interaction isolates idiosyncratic alpha.
    raw_signal = (0.5 * trend + 0.3 * abs_mom + 0.2 * liquidity_factor) * usd_regime
    final_signal = raw_signal / (vol_term.pow(0.5) + 1e-9)

    # 8. Final cross-sectional ranking
    # Ensures uniform signal distribution across the universe
    return RANK(final_signal)