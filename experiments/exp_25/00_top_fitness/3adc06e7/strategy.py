from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, DECAYLINEAR, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume data to compute microstructure and flow triggers
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Price-VWAP divergence: Capture relative pressure against daily benchmark
    # Divergence between close price and VWAP indicates exhaustion or accumulation
    price_pressure = (c - vwap) / (c + 1e-9)

    # 2. Abnormal Volume: Detect transient flow anomalies to refine signal entry
    # High relative volume to mean indicates institutional interest or liquidity rotation
    avg_vol = TS_MEAN(v, 60)
    abnormal_vol = v / (avg_vol + 1e-9)

    # 3. Volume-Price Interplay: Strength-of-trend confirmation
    # Use correlation of returns and volume to identify trend conviction
    v_p_conviction = CORR(RANK(ret), RANK(v), 30)

    # 4. Multi-factor synthesis
    # Combine pressure signals with volume conviction and normalized flow intensity
    # A long-only bias is maintained by targeting consistent price-to-vwap recovery
    raw_alpha = price_pressure * v_p_conviction * abnormal_vol

    # 5. Long-horizon smoothing to reduce turnover regularizer penalty
    # 180-day decay is chosen to target the internal target turnover < 10
    smoothed_alpha = DECAYLINEAR(raw_alpha, 180)

    # 6. Cross-sectional ranking for the final decision
    # Final output preserves the cross-sectional distribution using RANK
    return RANK(smoothed_alpha)