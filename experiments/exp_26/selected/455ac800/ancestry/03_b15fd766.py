from __future__ import annotations
import pandas as pd
from helper import IMAX, EMA, TS_MEAN, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract wide panels for cross-sectional operations
    high = panel['high'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    volume = panel['volume'].unstack('secid')

    # 2. Compute Amihud-style illiquidity proxy
    # We use abs(ret) divided by trading value to measure price impact per unit of volume
    # High illiquidity often predicts future reversal or compensation for liquidity risk
    illiquidity = (ret.abs() / (value + 1e-6)).rolling(20).mean()

    # 3. Compute Abnormal Volume
    # Signals appearing on high volume are structurally more significant
    avg_vol = EMA(volume, 60)
    abnormal_vol = volume / (avg_vol + 1e-6)

    # 4. Recency-weighted Price Anomaly (Mechanism: IMAX30)
    # Captures the structural recency of the price high within the window
    recency = IMAX(high, 30) / 30.0

    # 5. Combine: Recency signal conditioned by microstructure frictions
    # We prioritize names where liquidity is low (high illiquidity) and trading activity is high (abnormal volume)
    # This interaction filters the recency signal for higher quality price discovery
    signal = recency * illiquidity * abnormal_vol

    # 6. Apply smoothing to reduce turnover and enforce persistence
    # 40-day EMA significantly reduces signal churn compared to raw IMAX
    smoothed_signal = EMA(signal, 40)

    # 7. Final cross-sectional normalization
    # Using ZSCORE ensures the factor is standard-normal distributed across the cross-section,
    # which helps the beta-neutral book construction handle the ranking more effectively
    return ZSCORE(smoothed_signal)