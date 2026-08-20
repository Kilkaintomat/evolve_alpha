from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    v = panel['value'].unstack('secid')

    # 1. Microstructure: VWAP-Midpoint pressure (mean reversion signal)
    # Midpoint of high/low captures intraday price center vs volume-weighted price
    midpoint = (h + l) / 2.0
    pressure = (midpoint - vwap) / (c + 1e-9)

    # 2. Liquidity: Amihud illiquidity to dampen high-noise/low-depth names
    # Using 20-day mean to capture recent liquidity regime
    amihud = (ret.abs() / (v + 1e-9)).rolling(20).mean()
    
    # 3. Non-linear Interaction: Pressure suppressed by Amihud rank
    # Multiplicative interaction captures liquidity-sensitive mean reversion regimes
    raw_signal = pressure * (1.0 - RANK(amihud))

    # 4. Persistence: DecayLinear(126) balances responsiveness and turnover
    # More stable than EMA(360) and better at capturing localized alpha trends
    smoothed = DECAYLINEAR(raw_signal, 126)

    # 5. Beta-neutralization: Dynamic 20-day REGBETA for fast systemic risk stripping
    # Scaling by market-ret correlation to isolate idiosyncratic volatility regimes
    beta = REGBETA(ret, mkt, 20)
    res_alpha = smoothed - (beta.shift(1) * mkt)

    # Final cross-sectional rank
    return RANK(res_alpha)