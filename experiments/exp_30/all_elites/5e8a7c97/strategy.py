from __future__ import annotations
import pandas as pd
from helper import RANK, TS_MEAN, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel series
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Beta-neutralize returns to isolate idiosyncratic signal
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Calculate volume-based liquidity differential (volume momentum)
    v_diff = (TS_MEAN(v, 20) - TS_MEAN(v, 60)) / (TS_MEAN(v, 60) + 1e-9)

    # 3. Calculate liquidity pressure: VWAP to close deviation
    # Captures intraday liquidity strain as prices move away from volume-weighted averages
    liq_pressure = (c - vwap) / (c + 1e-9)

    # 4. Construct interaction factor: Liquidity-weighted volume momentum
    # We interact volume shifts with liquidity pressure to find over-extended assets
    raw_factor = v_diff * liq_pressure

    # 5. Apply decay smoothing to reduce signal turnover (turnover_optimization)
    # Ensures the signal persists over multiple bars rather than oscillating
    smoothed_factor = DECAYLINEAR(raw_factor, 10)

    # 6. Rank cross-sectionally for long-only book suitability
    return RANK(smoothed_factor)