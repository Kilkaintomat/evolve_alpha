from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, TS_MEAN, CORR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for cross-sectional alpha synthesis
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Normalized range-volatility to identify stability
    # Using 60-bar lookback for robust cross-sectional ordering
    range_vol = (h - l) / (c + 1e-9)
    vol_signal = RANK(range_vol.rolling(60).std())

    # 2. Liquidity: Amihud-inspired illiquidity proxy
    # Filters out noise in low-liquidity names to improve signal consistency
    illiquidity = abs(ret) / (val + 1e-9)
    amihud_signal = RANK(illiquidity.rolling(60).median())

    # 3. Momentum: Beta-residualized trend component
    # Using simple 20-bar return to capture short-to-medium term dynamics
    ret_20 = ret.rolling(20).mean()
    beta = ret_20.rolling(250).corr(mkt_ret) * (ret_20.rolling(250).std() / (mkt_ret.rolling(250).std() + 1e-9))
    resid_momentum = ret_20 - beta.shift(1) * mkt_ret

    # 4. Integrate components additively
    # Additive ranking avoids multiplicative sign instability while incorporating independent anomalies
    # We subtract the illiquidity factor to favor more liquid names
    raw_alpha = RANK(resid_momentum) - amihud_signal - vol_signal

    # 5. Persistance enforcement: 45-bar DECAYLINEAR
    # Balance between signal decay (15 bars) and turnover (90 bars) to optimize fitness
    smoothed_alpha = DECAYLINEAR(raw_alpha, 45)

    # 6. Return the cross-sectional rank for long-only book harness
    return RANK(smoothed_alpha)