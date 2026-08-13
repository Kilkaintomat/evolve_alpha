from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, EMA, REGBETA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core pricing and volume inputs
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Overnight gap (normalized)
    # Captures decoupling which is a high-conviction signal contributor
    prev_c = c.shift(1)
    overnight_gap = ZSCORE(np.log((o / (prev_c + 1e-9)).clip(0.95, 1.05)))

    # 2. Path Quality: Trend consistency via RSQUARE
    # Use 60-day window to align with structural alpha decay
    trend_consistency = RANK(RSQUARE_T(c, 60))

    # 3. Liquidity: Linear rank to maintain cross-sectional diversity
    # Avoids extreme concentration in the most liquid stocks
    amihud = (ret.abs() / (val + 1e-6)).rolling(60).mean()
    liquidity_filter = RANK(-amihud)

    # 4. Beta-Neutralization: 252-day window for stability
    # Forces signal to prioritize idiosyncratic alpha over market noise
    beta = REGBETA(ret, mkt_ret, 252)
    raw_signal = (0.4 * trend_consistency + 0.3 * overnight_gap + 0.3 * liquidity_filter)
    neutralized_signal = raw_signal - beta.shift(1) * mkt_ret

    # 5. Regime Filter: Stable 252-day market trend switch
    # Avoids volatile regime masking in low-volatility environments
    mkt_trend = mkt_ret.rolling(252).mean()
    regime_mask = np.where(mkt_trend > 0, 1.0, -0.5)

    # 6. Smoothing: 252-day EMA to force long-term signal persistence
    # Dramatically reduces turnover penalty and churn
    smoothed_signal = EMA(neutralized_signal, 252) * regime_mask

    # 7. Volatility Scaling: Robust 60-day realized vol Z-score
    # Prevents noise inflation in low-volatility regimes
    vol_adj = ret.rolling(60).std() + 1e-9
    final_signal = smoothed_signal / (1.0 + ZSCORE(vol_adj).clip(0, 5))

    # Final cross-sectional ranking
    return RANK(final_signal)