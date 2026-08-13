from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Macro-Regime Dampener: Replaced sign with tanh for smooth transitions
    # 126-day trends provide persistence without binary noise
    usd_delta = np.log(usdrub).diff(126)
    oil_delta = np.log(brent).diff(126)
    macro_regime = np.tanh(usd_delta + oil_delta)

    # 2. Residual Momentum: Extended 252-bar window for better stability
    # Beta-neutralization using 126-day window for regime-consistent beta estimates
    beta = REGBETA(ret, mkt_ret, 126).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9)

    # 3. Microstructure: Corwin-Schultz spread proxy to filter liquidity
    # High spreads indicate fragmentation, filtering for higher quality assets
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 20))

    # 4. Volatility Scaling: Parkinson range to dampen high-volatility spikes
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = EMA(park, 60) / (EMA(park, 252) + 1e-9)

    # 5. Volume Flow: Relative volume trend
    # identifies institutional accumulation patterns
    vol_trend = vol / TS_MEAN(vol, 126).replace(0, 1e-9)

    # 6. Composite Signal: Integration of trend, liquidity, and volume
    # Weighted to prioritize persistent momentum while penalizing illiquid spreads
    raw_signal = (0.5 * RANK(trend_signal) + 0.3 * RANK(vol_trend) - 0.2 * cs_spread) * macro_regime / (vol_dampener + 1.0)

    # 7. Final ranking ensures a valid cross-sectional distribution
    return RANK(raw_signal)