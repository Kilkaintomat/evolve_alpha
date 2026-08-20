from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, TS_SUM, TS_CORR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract raw data
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Amihud Illiquidity / Pressure: Normalized price impact
    # Price change relative to value traded identifies institutional accumulation
    price_change = ret.abs()
    illiquidity = price_change / (val + 1e-9)
    # Rank liquidity to ensure cross-sectional stability
    inv_liq = RANK(illiquidity * -1.0)

    # 2. Volume-Weighted Price-VWAP Divergence
    # Captures mean reversion to volume-weighted fair value
    # Use EMA to slow down the signal for higher persistence
    pressure = (vw - c) / (c + 1e-9)
    pressure_rank = RANK(pressure)

    # 3. Liquidity-Weighted Momentum
    # Captures conviction-based trends; rank to prevent outlier dominance
    vw_ret = EMA(ret * vol, 20) / (EMA(vol, 20) + 1e-9)
    mom_rank = RANK(vw_ret)

    # 4. Composite signal construction
    # Blend pressure and momentum using rank-based weighting for balance
    # The components are already ranked, so they contribute equally to the cross-section
    raw_signal = inv_liq + pressure_rank + mom_rank

    # 5. Long-term smoothing: Reducing turnover costs
    # 120 days is chosen to capture persistent trends while staying within reasonable signal horizon
    smoothed = EMA(raw_signal, 120)

    # 6. Final cross-sectional normalization
    # Ensuring the final factor is centered for the B2 projection
    return RANK(smoothed)