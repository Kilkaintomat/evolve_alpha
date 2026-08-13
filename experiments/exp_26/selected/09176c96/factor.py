from __future__ import annotations
import pandas as pd
from helper import EMA, RANK, TS_MEAN, TS_RANK, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking components for cross-sectional processing
    # Using adj_close for returns and close for price-based liquidity measures
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure: Parkinson Volatility adjustment for intraday momentum
    # Dividing by range reduces noise from daily volatility spikes
    parkinson_vol = (high / (low + 1e-9)).apply(lambda x: x**2).rolling(20).mean()
    intraday_momentum = (close / open_p - 1) / (parkinson_vol + 1e-9)

    # 2. Liquidity: Rank-normalized relative volume to stabilize signal
    # Liquidity weighting ensures participation in institutional-conviction moves
    avg_vol = TS_MEAN(vol, 60)
    rel_vol = vol / (avg_vol + 1e-9)
    liq_factor = TS_RANK(rel_vol, 60)

    # 3. Residualization: Remove beta exposure to focus on stock-specific alpha
    # Estimating beta with a 252-window to ensure robustness
    beta = REGBETA(ret, mkt_ret, 252)
    # Apply lag to avoid look-ahead bias in beta-neutralization
    alpha_signal = intraday_momentum * liq_factor - (beta.shift(1) * mkt_ret)

    # 4. Smoothing: EMA ensures persistence and reduces trade turnover
    # Using a 10-day window to balance decay horizon and turnover costs
    smoothed = EMA(alpha_signal, 10)
    
    # Return cross-sectional rank for the long-short book construction
    return RANK(smoothed)