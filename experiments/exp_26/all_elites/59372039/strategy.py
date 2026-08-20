from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, ZSCORE, SHIFT, REGBETA, TS_MEAN, TS_MAX, TS_MIN, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for cross-sectional operations
    adj_close = panel['adj_close'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Brent-Beta exposure: Sensitivity to Brent innovations
    # Capture structural energy-related risk; calculate returns of Brent to estimate beta
    brent_ret = brent.pct_change(1)
    brent_beta = REGBETA(ret, brent_ret, 60)
    
    # 2. Dynamic macro-regime filter: flip beta exposure based on Brent price trend
    # This forces the factor to adapt its macro-tilt based on the 20-day oil trend
    brent_trend = TS_MEAN(brent_ret, 20)
    regime_multiplier = np.sign(brent_trend)
    
    # 3. Mean-reversion component: 5-day return reversal
    # Diversify alpha sources by capturing short-term mean reversion, which often exhibits low correlation with momentum
    reversal = -(ret.rolling(5).mean())

    # 4. Volatility-adjusted momentum (60-day)
    # Normalizing trend by liquidity/turnover for robust cross-sectional ordering
    turnover_avg = turnover.rolling(60).mean()
    liquid_momentum = (ret.rolling(60).mean()) / (turnover / (turnover_avg + 1e-9))

    # 5. Composite Alpha Construction with regime filtering
    # Combine trend, reversal, and beta-exposure; all components are Z-scored
    raw_alpha = (ZSCORE(liquid_momentum) + 0.5 * ZSCORE(reversal)) * (regime_multiplier * brent_beta.shift(1))

    # 6. Path-quality filter: Suppress signals during severe drawdowns
    # Normalize by 60d max drawdown to avoid buying into falling knives
    rolling_max = adj_close.rolling(60).max()
    drawdown = (adj_close - rolling_max) / (rolling_max + 1e-9)
    calmar_filter = 1.0 + drawdown
    
    # 7. Apply smoothing and final ZSCORE for portfolio harness
    # EMA 40 reduces churn while maintaining enough signal responsiveness to outperform the turnover regularizer
    final_factor = EMA(raw_alpha * calmar_filter, 40)
    return ZSCORE(final_factor)