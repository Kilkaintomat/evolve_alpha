from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives: prices and volume
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Beta-neutralized idiosyncratic return
    # Estimated over 252 days for stable decomposition
    beta = REGBETA(ret, mkt_ret, 252)
    idiosyncratic_ret = ret - (beta.shift(1) * mkt_ret)

    # 2. Microstructure: VWAP pressure
    # Deviation of close from VWAP is an institutional order flow signal
    vwap_dev = (c / (vwap + 1e-9)) - 1.0

    # 3. Liquidity: Amihud impact (Abs ret / volume)
    # Captures price sensitivity to order flow; low value implies high liquidity
    amihud = abs(ret) / (v + 1e-9)

    # 4. Volatility normalization using robust rolling std of idiosyncratic returns
    # Cipped to prevent division by zero or extreme outliers
    vol_norm = 1.0 / (TS_STD(idiosyncratic_ret, 20).clip(upper=0.2) + 1e-9)

    # 5. Composite signal: Weighted additive ensemble
    # Use signs and weights to target idiosyncratic alpha and liquidity shocks
    # Avoid multiplicative noise
    raw_signal = (0.4 * RANK(idiosyncratic_ret) - 0.3 * RANK(vwap_dev) - 0.3 * RANK(amihud)) * vol_norm

    # 6. Apply decay to manage signal churn
    # Moving from 10 to 45 bars to reduce turnover and stabilize the rank IC
    final_factor = DECAYLINEAR(raw_signal, 45)

    # Return final ranking
    return RANK(final_factor)