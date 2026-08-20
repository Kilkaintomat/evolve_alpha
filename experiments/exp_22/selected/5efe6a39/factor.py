from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel series for cross-sectional operations
    # Using adj_close, open, low, high, and volume to construct microstructure signals
    c = panel['adj_close'].unstack('secid')
    cp = c.shift(1)
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Overnight Gap Behavior: Captures structural overnight information diffusion.
    # Using log-returns of the overnight gap to identify momentum-reversal patterns at the open.
    gap = np.log(o / cp)

    # 2. Amihud Liquidity Proxy: Relative impact of return on volume.
    # Measures the cost of liquidity/price sensitivity; anomalies here reveal structural frictions.
    amihud = abs(ret) / (v / TS_MEAN(v, 60) + 1e-9)

    # 3. Microstructure Range: Parkinson range volatility as a normalized volatility metric.
    # More robust than simple std-dev, captures intraday volatility structure.
    range_vol = np.log(h / l)

    # 4. Integrate signals into a cross-sectional composite.
    # Ranking these components reduces sensitivity to extreme outliers and regime-specific noise.
    # We flip the gap signal to capture mean-reversion and rank liquidity measures.
    raw_signal = RANK(-gap) - RANK(amihud) - RANK(range_vol)

    # 5. Final normalization.
    # Single-pass cross-sectional ranking provides a stable signal without redundant smoothing,
    # reducing autocorrelation and improving the information decay profile.
    return RANK(raw_signal)