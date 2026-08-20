from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, ZSCORE, TS_RANK, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    close = panel['adj_close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Overnight Sentiment Gap
    gap = (open_p / close.shift(1)) - 1.0

    # 2. Intraday Momentum
    intra = (close / open_p) - 1.0

    # 3. Microstructure Conviction: Volume-weighted trend (15d horizon for agility)
    vw_trend = EMA(ret * vol, 15) / (EMA(vol, 15) + 1e-9)

    # 4. Liquidity Scaling: Amihud-based illiquidity penalty to favor liquid names
    amihud = (ret.abs() / (val + 1e-9)).rolling(60).median()
    liq_factor = 1.0 / (1.0 + RANK(amihud))

    # 5. Signal Synthesis: Combine components with liquidity conviction
    # Use shorter lookbacks to match decay horizon and reduce autocorrelation
    raw_signal = (-RANK(gap) - RANK(intra) + RANK(vw_trend)) * liq_factor

    # 6. Non-linear Regime Gate: Scaling via inverse volatility to dampen noise
    # Using a 20d volatility to capture current market regime
    mkt_vol = mkt_ret.rolling(20).std()
    regime_gate = 1.0 / (1.0 + mkt_vol.rolling(60).mean())

    # 7. Final Normalization: ZSCORE for stable projection
    final_signal = raw_signal * regime_gate
    return ZSCORE(final_signal)