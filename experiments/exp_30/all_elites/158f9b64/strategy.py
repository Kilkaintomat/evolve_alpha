from __future__ import annotations
import pandas as pd
from helper import RANK, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking columns to wide format for cross-sectional operations
    adj_close = panel["adj_close"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    vol = panel["volume"].unstack("secid")
    val = panel["value"].unstack("secid")

    # Beta calculation: estimate market sensitivity on trailing 250 bars
    beta = REGBETA(ret, mkt_ret, 250)
    
    # Beta-neutralization: remove market-correlated component from stock returns
    # We shift beta by 1 to ensure no look-ahead bias in the estimation
    residual_ret = ret - beta.shift(1) * mkt_ret
    
    # Liquidity weighting: use volume-to-value ratio as a proxy for microstructure ease
    # Higher volume for fixed value implies better liquidity
    liq_weight = (vol / (val + 1e-6)).clip(0, 1)
    
    # Momentum signal: smoothed residual return weighted by liquidity
    # 60-bar EMA provides a stable trend signal compared to daily deltas
    signal = EMA(residual_ret * liq_weight, 60)
    
    # Final cross-sectional ranking
    return RANK(signal)