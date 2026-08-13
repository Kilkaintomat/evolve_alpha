from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for vectorised processing across secids
    c = panel['adj_close'].unstack('secid')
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

    # 2. Liquidity: Amihud illiquidity to dampen high-noise names
    # Increased window to 63 to capture stable liquidity regimes, avoiding 20-day noise
    amihud = (ret.abs() / (v + 1e-9)).rolling(63).mean()

    # 3. Liquidity-conditioned signal interaction
    # Multiplicative interaction captures liquidity-sensitive mean reversion regimes
    raw_signal = pressure * (1.0 - RANK(amihud))

    # 4. Persistence: DecayLinear(126) for trend stability
    smoothed = DECAYLINEAR(raw_signal, 126)

    # 5. Beta-neutralization: 20-day REGBETA for fast systemic risk stripping
    beta = REGBETA(ret, mkt, 20)
    res_alpha = smoothed - (beta.shift(1) * mkt)

    # 6. Final rank smoothing: Apply a 20-day MA to the rank order
    # This forces persistence in the portfolio and lowers annual turnover penalty
    ranked = RANK(res_alpha)
    final_signal = ranked.rolling(20).mean()

    # Final cross-sectional rank of the smoothed signal
    return RANK(final_signal)