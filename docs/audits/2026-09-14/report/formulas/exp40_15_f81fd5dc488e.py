from __future__ import annotations
import pandas as pd
from helper import DELTA, EMA, RANK, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, volume, and market context
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Price Momentum (10 bars = 1 trading day)
    # Using mid price as a proxy for trend to be robust to bid-ask bounce
    mid = (h + l) * 0.5
    momentum = DELTA(mid, 10)

    # 2. Liquidity/Volatility interaction
    # (h-l)/v captures 'cost of movement' or illiquidity; high values indicate low liquidity
    # Adding small epsilon to volume to avoid division-by-zero on illiquid bars
    illiquidity = (h - l) / (v + 1e-6)

    # 3. Combine and Smooth
    # Interaction between momentum and liquidity intensity; smoothed to reduce churn
    raw_signal = momentum * illiquidity
    smoothed = EMA(raw_signal, 60)

    # 4. Market Neutralization
    # Calculate rolling beta; shift by 1 to ensure strictly past-only estimation
    beta = REGBETA(smoothed, mkt_ret, 30)
    neutral_signal = smoothed - beta.shift(1) * mkt_ret

    # 5. Cross-sectional normalization
    # Rank ensures stable cross-sectional properties for portfolio construction
    return RANK(neutral_signal)