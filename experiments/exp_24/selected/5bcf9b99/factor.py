from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, REGBETA, DECAYLINEAR, RSQUARE_T, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # 1. Idiosyncratic Risk Component: Beta-neutral returns using 252-day estimation window
    beta = REGBETA(ret, mkt_ret, 252)
    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret

    # 2. Path Quality: Trend persistence normalized by Parkinson volatility to ensure return quality
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(50, min_periods=20).mean()
    trend_consistency = RSQUARE_T(c, 60) / (parkinson + 1e-9)

    # 3. Volume-Weighted Momentum: Captures liquidity-sensitive trends while reducing noise from price-only momentum
    mom_weighted = (c / c.shift(60) - 1) * ZSCORE(vol.rolling(60).mean())
    
    # 4. Regime Mask: Simple local market-volatility filtering instead of macro-conditional noise
    mkt_ema = EMA(mkt_ret, 60)
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(2.0 * mkt_ema / mkt_vol)

    # 5. Signal Synthesis: Additive construction focusing on strongest persistent components
    # Relegating reversal proxies to secondary importance; prioritizing trend consistency and momentum
    raw_signal = (0.5 * ZSCORE(trend_consistency) + 0.3 * ZSCORE(mom_weighted) + 0.2 * ZSCORE(idiosyncratic_ret))
    
    # 6. Optimized Smoothing: Using longer DECAYLINEAR windows to curb annual signal turnover and fit information horizon
    # Longer windows stabilize rankings and reduce the turnover regularizer penalty
    smoothed_signal = DECAYLINEAR(raw_signal, 252) * regime_mask
    
    # Rank final cross-sectional output
    return RANK(smoothed_signal)