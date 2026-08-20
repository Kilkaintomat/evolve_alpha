from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, EMA, SHIFT, TS_STD, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core primitives
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['turnover'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    cp = SHIFT(c, 1)

    # 1. Microstructure: Normalized overnight gap scaled by 20-day volatility
    # Scales the gap by recent uncertainty to prioritize signal in stable regimes
    gap = (o / (cp + 1e-9)) - 1.0
    vol_scalar = 1.0 / (TS_STD(ret, 20) + 1e-9)
    norm_gap = ZSCORE(gap * vol_scalar)

    # 2. Liquidity: Price-VWAP divergence (Amihud-style pressure)
    # Captures transient institutional liquidity imbalances
    price_pressure = (c / (vwap + 1e-9)) - 1.0

    # 3. Abnormal Volume: Clipping at 95th percentile (represented by 5.0 cap)
    # Clamping noise from extreme liquidity events to maintain cross-sectional stability
    avg_vol = EMA(v, 60)
    abnormal_vol = (v / (avg_vol + 1e-9)).clip(0, 5.0)

    # 4. Macro conditioning: Rolling correlation with USDRUB
    # Adopts a macro-regime interaction to diversify from pure micro-structure signals
    macro_factor = TS_CORR(ret, usdrub, 60)

    # 5. Fusion: Combined signal with non-linear liquidity interaction
    # Pressure multiplied by volume identifies high-conviction liquidity exhaustion
    alpha_raw = ZSCORE(norm_gap) + 0.8 * ZSCORE(price_pressure * abnormal_vol) + 0.5 * ZSCORE(macro_factor)

    # 6. Smoothing: 90-bar EMA to reduce turnover and align with low-churn requirements
    smoothed_alpha = EMA(alpha_raw, 90)

    # 7. Final cross-sectional ranking
    return RANK(smoothed_alpha)