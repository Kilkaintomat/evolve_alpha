from __future__ import annotations
import pandas as pd
from helper import SHIFT, RANK, REGBETA, TS_STD, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack raw panel data
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Price-VWAP Deviation (Microstructure): Captures temporary price inefficiency relative to volume
    price_vwap_dev = (c / (vwap + 1e-12)) - 1.0

    # 2. Amihud Liquidity Factor: Normalize by turnover to identify quality information
    amihud = (ret.abs() / (val + 1e-12)).rolling(20).mean()
    liquidity_factor = 1.0 / (1.0 + amihud * 1e6)

    # 3. Volatility Scaling: Stabilize the signal by penalizing unstable periods
    vol_scale = 1.0 / (TS_STD(ret, 20) + 1e-8)

    # 4. Composite Additive Alpha: Combine signals independently to maintain RankIC robustness
    # Use ZSCORE to make components comparable across the cross-section
    raw_alpha = ZSCORE(price_vwap_dev) + ZSCORE(liquidity_factor) + ZSCORE(vol_scale)

    # 5. Beta-Residualization: Explicitly remove market-wide sensitivity for idiosyncratic alpha
    # Use a long-window beta to avoid high turnover
    beta = REGBETA(raw_alpha, mkt, 252)
    resid_alpha = raw_alpha - beta.shift(1) * mkt

    # 6. Final Ranking: The continuous cross-sectional signal
    return RANK(resid_alpha)