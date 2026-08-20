from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core price and liquidity data for microstructure analysis
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    prev_c = panel['close'].unstack('secid').shift(1)

    # 1. Microstructure: VWAP-to-Close deviation captures intraday buying/selling pressure
    # High vwap-to-close indicates distribution, low indicates accumulation
    vwap_dev = (vw / c) - 1.0

    # 2. Microstructure: Overnight gap (open vs previous close)
    # Captures frictions occurring during market halts
    gap = np.log(o / prev_c)

    # 3. Amihud liquidity proxy: return impact per unit of value traded
    # Normalized with a small constant for numerical stability
    amihud = np.abs(ret) / (val + 1e-6)

    # 4. Integrate signals using normalized weights and cross-sectional RANK to reduce outlier dominance
    # The signal combines pressure, gap, and liquidity friction
    # We use ZSCORE for individual components to equalize scale before RANKing
    raw_signal = 0.4 * ZSCORE(vwap_dev) + 0.3 * ZSCORE(gap) + 0.3 * ZSCORE(amihud)

    # 5. Smoothing and cross-sectional stabilization
    # EMA(5) reduces high-frequency noise that drives the excessive turnover observed in lineage
    smoothed_signal = EMA(raw_signal, 5)

    # 6. Final RANK normalization ensures cross-sectional consistency for beta-neutral projection
    # This forces the factor into a stable distribution each bar, reducing turnover_reg
    return RANK(smoothed_signal)