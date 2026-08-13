from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, TS_STD, REGBETA, EMA, ZSCORE, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy using 60-day window
    # Captures liquidity information via high-low price range
    hl_ratio = np.log(high / (low + 1e-9)) ** 2
    cs_spread = hl_ratio.rolling(60).mean()

    # 2. Amihud liquidity measure for high execution cost penalty
    # Standardized to improve cross-sectional stability
    amihud = ZSCORE(abs(ret) / (val + 1e-6))

    # 3. Overnight Alpha: Log gap return to capture overnight risk premiums
    gap = np.log(o / (prev_c + 1e-9))

    # 4. Interaction term: Amihud * gap captures liquidity-conditioned overnight behavior
    # This isolates alpha that is less susceptible to high-liquidity execution spikes
    liquidity_gap = gap * amihud

    # 5. Path Quality: 60-day trend measure instead of 252-day high
    # Shortened lookback to capture more recent price dynamics
    trend_60 = (c / c.shift(60)) - 1.0

    # 6. Smoother Market Regime Filter using tanh for stable transitions
    # Tanh slope reduced to 5 for gentler, more nuanced regime reaction
    mkt_ema_fast = EMA(mkt_ret, 60)
    mkt_ema_slow = EMA(mkt_ret, 252)
    regime_filter = np.tanh(5 * (mkt_ema_fast - mkt_ema_slow))

    # 7. Raw Alpha Signal assembly
    # Balanced microstructure and liquidity-driven signals
    raw_signal = -0.3 * RANK(cs_spread) + 0.2 * RANK(gap) + 0.1 * RANK(trend_60) - 0.2 * amihud + 0.1 * RANK(liquidity_gap)
    
    # 8. Beta-neutralize with 60-day window to maintain responsiveness
    beta = REGBETA(raw_signal, mkt_ret, 60)
    alpha_signal = raw_signal - (beta.shift(1) * mkt_ret)
    
    # 9. Apply regime filtering and power transform for tail sensitivity
    # Power reduced to 1.1 to avoid over-magnifying noise in the rankings
    final_signal = SIGNEDPOWER(alpha_signal * regime_filter, 1.1)

    # 10. Smoothing: DECAYLINEAR(60) reduces signal latency for faster turnover adaptation
    final_alpha = DECAYLINEAR(final_signal, 60)

    # Return final cross-sectional rank
    return RANK(final_alpha)