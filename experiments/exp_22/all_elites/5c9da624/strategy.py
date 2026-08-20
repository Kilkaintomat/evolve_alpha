from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_MEAN, TS_STD, REGBETA, DECAYLINEAR, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    div_yield = panel['div_yield'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Adjusted to 60d EMA to capture structural shifts instead of daily noise
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 60))

    # 2. Residual Trend: Beta-neutral momentum using 120d window
    # Smoother lookback reduces turnover and captures persistent relative performance
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_strength = EMA(res_ret, 120) / (TS_STD(res_ret, 60) + 1e-9)
    trend_signal = RANK(trend_strength)

    # 3. Liquidity-risk premium: Interaction of relative turnover and momentum
    # This captures the premium for holding stocks when trading volume spikes
    turnover_ratio = (vol / TS_MEAN(vol, 60).replace(0, 1e-9))
    liq_risk = RANK(turnover_ratio * trend_strength)

    # 4. Overnight gap signal: Capture panic-selling reversals
    # Uses 60d windows for stability, filters by volume sentiment
    gap = (o / c.shift(1)) - 1.0
    gap_signal = RANK(EMA(gap, 60)) * RANK(np.tanh(vol / TS_MEAN(vol, 60)))

    # 5. Macro/Style components: USDRUB trend and Dividend Yield
    macro_signal = RANK((usdrub / usdrub.shift(60)) - 1.0)
    yield_signal = RANK(div_yield)

    # 6. Final signal construction: Ensemble for stability
    # Weights balanced to emphasize trend and risk-premium while damping microstructure noise
    raw_signal = (0.35 * trend_signal + 0.2 * liq_risk + 0.15 * macro_signal + 0.1 * yield_signal + 0.1 * gap_signal - 0.1 * cs_spread)

    # Final ranking with DECAYLINEAR to ensure smooth decay of information
    return RANK(DECAYLINEAR(raw_signal, 40))