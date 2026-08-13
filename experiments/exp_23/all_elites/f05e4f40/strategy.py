from __future__ import annotations
import pandas as pd
from helper import RSQUARE_T, REGBETA, DECAYLINEAR, RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack time-series data for cross-sectional processing
    close = panel['close'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # Calculate raw 30-bar R-squared as a measure of trend linearity
    # Increasing window from 10 to 30 to improve signal persistence
    raw_trend = RSQUARE_T(close, 30)

    # Residualize trend against market beta to isolate idiosyncratic momentum
    # REGBETA captures the sensitivity to market returns over a 60-bar window
    beta = REGBETA(close.pct_change(), mkt_ret, 60)
    beta_adj_trend = raw_trend - (beta.shift(1) * mkt_ret)

    # Condition linearity on microstructure liquidity
    # Division by turnover ratio filters out trends that lack robust volume support
    # We add 1e-9 to avoid division by zero in null-volume bars
    liq_cond_trend = beta_adj_trend / (turnover + 1e-9)

    # Smooth the resulting signal to reduce rank churn and turnover costs
    # DECAYLINEAR over 20 bars balances responsiveness with stability
    smoothed_alpha = DECAYLINEAR(liq_cond_trend, 20)

    # Final cross-sectional ranking to standardize the alpha
    # Using ZSCORE first to normalize scale, then RANK for robust ordinal signal
    return RANK(ZSCORE(smoothed_alpha))