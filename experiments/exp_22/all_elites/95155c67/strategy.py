from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking input primitives for efficient cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Residual Trend: Beta-neutral momentum using 120-day decay
    # Longer memory promotes stability; beta-neutralization removes market drift
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = DECAYLINEAR(res_ret, 120)

    # 2. Information Diffusion: Overnight gap signal
    # Captures overnight sentiment which is often under-reflected in open prices
    gap_signal = RANK((o / c.shift(1)) - 1.0)

    # 3. Microstructure: Intraday reversal (10d EMA)
    # Shortened window to 10d to better capture transient mean-reversion frictions
    intraday_rev = -RANK(EMA((c / o) - 1.0, 10))

    # 4. Liquidity-Volume Interplay: Relative Volume Ratio
    # Identifies abnormal volume anomalies independent of price-based microstructure
    rel_vol = vol / (TS_MEAN(vol, 60) + 1e-9)

    # 5. Volatility Regime filter: Rank-based dampener
    # Using RANK instead of ZSCORE prevents extreme sensitivity to volatility spikes
    res_vol = TS_STD(res_ret, 60)
    vol_dampener = 1.0 / (1.0 + RANK(res_vol))

    # 6. Composite Construction: Combine trend, gap, reversal, and liquidity
    # Weights balanced to emphasize stable microstructure while maintaining trend exposure
    raw_signal = (0.3 * RANK(trend) + 0.2 * gap_signal + 0.3 * intraday_rev + 0.2 * RANK(rel_vol)) * vol_dampener

    # 7. Final ranking provides cross-sectional factor
    # RANK ensures uniform distribution and neutralizes outliers across the ticker universe
    return RANK(raw_signal)