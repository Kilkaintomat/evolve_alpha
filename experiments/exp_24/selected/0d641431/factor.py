from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, ZSCORE, RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core data for cross-sectional processing
    close = panel['adj_close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    prev_close = close.shift(1)

    # 1. Beta-neutral residual returns using 30-day window
    # Captured as stock-specific performance relative to the market factor
    beta = REGBETA(ret, mkt_ret, 30)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Corwin-Schultz-like spread estimation for liquidity
    # High/Low ratios provide a cleaner microstructure spread proxy than raw volume
    h_l_ratio = np.log(high / (low + 1e-9))**2
    spread_proxy = h_l_ratio.rolling(5).mean()
    liquidity_score = 1.0 / (spread_proxy + 1e-9)

    # 3. Overnight-to-intraday lead-lag signal
    # Captures mean-reversion or follow-through from the overnight gap
    gap = (open_p - prev_close) / (prev_close + 1e-9)
    gap_signal = -1.0 * gap

    # 4. Signal synthesis combining liquidity-adjusted residuals and gap
    # Using additive logic to allow both microstructure and sentiment to contribute
    raw_signal = (ZSCORE(res_ret) * liquidity_score) + ZSCORE(gap_signal)

    # 5. Trend Quality Gating
    # RSQUARE_T ensures the signal identifies stable trends rather than erratic noise
    trend_qual = RSQUARE_T(ret, 40)

    # 6. Adaptive smoothing with 40-bar EMA for responsiveness
    # Reduced window captures short-term alpha drift while maintaining stability
    smoothed_alpha = EMA(raw_signal * (0.5 + 0.5 * trend_qual), 40)

    # Return raw cross-sectional ranking
    return RANK(smoothed_alpha)