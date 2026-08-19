from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, REGBETA, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Idiosyncratic Return: Isolate alpha using 60-bar beta
    # Shorter beta window captures regime-shifting idiosyncratic risk better than 250-bar
    beta = REGBETA(ret, mkt, 60)
    resi_ret = ret - beta.shift(1) * mkt

    # 2. Distance to High: Momentum-reversal anchor
    # Stocks far from their 252-bar high often exhibit mean-reversion tendencies
    dist_to_high = c / TS_MAX(h, 252)

    # 3. Liquidity Filter: Use turnover instead of raw volume
    # Normalizing volume by shares outstanding makes liquidity comparable across the cross-section
    liq_factor = ZSCORE(turnover.rolling(60).median())

    # 4. Signal Construction: Combine residual return, distance to high, and liquidity
    # Negative weighting targets mean reversion of overextended price moves
    # Conditioned by liq_factor to favor more liquid, tradable names
    raw_alpha = -(resi_ret + dist_to_high)
    conditioned_alpha = raw_alpha * liq_factor

    # 5. Signal Smoothing: Use 40-bar decay
    # Balances signal persistence with the need to avoid excessive turnover penalties
    smoothed_alpha = DECAYLINEAR(conditioned_alpha, 40)

    # Final cross-sectional normalization for the long-only book
    return ZSCORE(smoothed_alpha)