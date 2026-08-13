from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, REGBETA, ZSCORE, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Volume-Weighted Price Acceleration: compare closing price relative to VWAP
    # Institutional accumulation shows up when close trades above VWAP on high relative volume
    price_accel = (close / (vwap + 1e-9)) - 1.0
    vol_rel = val / val.rolling(20).median()
    accel_signal = RANK(price_accel * vol_rel)

    # 2. Overnight and Intraday Gap decomposition for microstructure mean-reversion
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight_ret - intraday_ret)

    # 3. Responsive 5-day Realized Volatility Regime Gate
    # Replacing global Parkinson with 5-day realized vol to fix martin_recency issues
    realized_vol = ret.rolling(5).std()
    regime_gate = 1.0 / (1.0 + ZSCORE(realized_vol).clip(0, None))

    # 4. Liquidity Gate: Amihud Liquidity measure
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(5.0 * (amihud_rel - 1.0))) 

    # 5. Combined Signal integration: Higher weight on acceleration over slow momentum
    raw_signal = (accel_signal * liq_gate) + (0.4 * gap_alpha)

    # 6. Final smoothing: Short 3-day EMA to reduce lag and improve T+1 execution
    # This balances the need for signal stability without the turnover penalty of long windows
    return RANK(EMA(raw_signal * regime_gate, 3))