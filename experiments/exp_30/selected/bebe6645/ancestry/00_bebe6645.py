from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data into wide panels for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # Beta-residualization to focus on idiosyncratic alpha
    # Using 250-bar window for stable beta estimation
    beta = REGBETA(ret, mkt, 250)
    resi_ret = ret - beta.shift(1) * mkt
    
    # Intraday microstructure components:
    # 1. Overnight gap: measures overnight sentiment, prone to mean reversion.
    # 2. VWAP distance: measures liquidity pressure (price vs average trade price).
    # 3. Abnormal volume: ratio of current volume to 60-bar median volume.
    overnight_ret = (o / SHIFT(adj_c, 1)) - 1
    intraday_pressure = (c / v) - 1
    vol_ma = vol.rolling(60).median()
    abnormal_vol = (vol / (vol_ma + 1e-9)).clip(0.5, 2.0)
    
    # Volatility scaling for microstructure signals to avoid high-noise regimes
    vol_scaler = 1.0 / (ret.rolling(60).std() + 1e-9)
    
    # Combine idiosyncratic return with microstructure pressure signals
    # Negative weighting on pressure terms for mean reversion logic
    # Apply abnormal volume to dampen signals during low-activity periods
    raw_alpha = (resi_ret - (0.5 * overnight_ret) - (0.5 * intraday_pressure)) * vol_scaler * abnormal_vol
    
    # Smoothing with a 40-bar decay to improve signal persistence and reduce signal turnover,
    # which addresses the high churn observed in parent lineage.
    smoothed_alpha = DECAYLINEAR(raw_alpha, 40)
    
    # Cross-sectional normalization to ensure the ranking is robust
    # and centered across the liquid universe.
    return ZSCORE(smoothed_alpha)