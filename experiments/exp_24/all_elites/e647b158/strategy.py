from __future__ import annotations
import pandas as pd
from helper import REGBETA, SLOPE_T, EMA, RANK, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract raw data into wide formats for cross-sectional calculation
    c = panel['close'].unstack('secid')
    r = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    v = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Idiosyncratic Alpha extraction via beta-residualization
    # Using a 250-bar rolling window to ensure beta reflects the current regime
    beta = REGBETA(r, mkt, 250)
    res_ret = r - (beta.shift(1) * mkt)

    # 2. Microstructure component: Close-VWAP divergence
    # Captures execution pressure and short-term mean-reversion
    divergence = (c - vwap) / (vwap + 1e-9)
    
    # 3. Dynamic noise filter: Amihud-like penalty for high volatility relative to turnover
    # Filter out lottery-like spikes where ruble turnover is low relative to price change
    vol_adj = TS_STD(res_ret, 20)
    noise_filter = 1.0 / (1.0 + (abs(res_ret) / (v + 1e-9)))
    
    # 4. Combine trend (SLOPE_T) and microstructure (divergence)
    # Trend identifies persistence, divergence identifies transient imbalances
    trend = SLOPE_T(res_ret.cumsum(), 60)
    combined_signal = (trend * 0.5) + (ZSCORE(divergence) * 0.5)

    # 5. Apply volatility-adjusted scaling and EMA smoothing
    # 30-day EMA strikes a balance between signal decay and turnover control
    scaled_signal = combined_signal * noise_filter
    smooth = EMA(scaled_signal, 30)

    # Final cross-sectional normalization for ranking eligibility
    return RANK(ZSCORE(smooth))