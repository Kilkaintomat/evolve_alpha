from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack panel data for cross-sectional operations
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Residual Momentum (252-day): Capture long-term idiosyncratic drift
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 252)

    # 2. Volume-Price Correlation: Capture liquidity-informed drift
    # Correlation of daily returns and volume identifies institutional conviction
    # Using rolling 20-day window for responsiveness without excessive noise
    vol_price_corr = ret.rolling(20).corr(volume)

    # 3. Macro-Regime Filter: Dual-source shock stabilization
    # Scaling by the inverse of recent macro volatility to protect against regime shifts
    fx_ret = (usdrub / usdrub.shift(1)) - 1.0
    brent_ret = (brent / brent.shift(1)) - 1.0
    combined_vol = (fx_ret**2 + brent_ret**2).rolling(60).mean().pow(0.5)
    regime_adj = 1.0 / (combined_vol + 1e-6)

    # 4. Composite signal assembly: Momentum balanced by liquidity flows
    # Reduced volatility from regime-adjustment maintains signal integrity
    raw_signal = (momentum + 0.3 * vol_price_corr) * regime_adj

    # 5. Final Cross-Sectional Ranking: Z-score captures relative strength
    # RANK ensures signal stability across the cross-section
    return RANK(ZSCORE(raw_signal))