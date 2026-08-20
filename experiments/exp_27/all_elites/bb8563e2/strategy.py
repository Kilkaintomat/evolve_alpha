from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, CORR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives; using ruble turnover (value) for liquidity adjustments
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vw = panel['vwap'].unstack('secid')

    # 1. Microstructure: VWAP pressure
    # Represents intraday mean-reversion opportunity
    vwap_pressure = (c / vw - 1)

    # 2. Liquidity Risk: Amihud-style illiquidity proxy
    # Identifying structural liquidity risk through return sensitivity to rubber turnover
    # Using 20-day mean to ensure the liquidity signal is stable and not noise-prone
    amihud = TS_MEAN(np.abs(ret) / (val + 1e-6), 20)
    liq_factor = ZSCORE(amihud)

    # 3. Informed Flow: Volume-Price trend interaction
    # Using 20-day correlation between returns and volume to confirm flow direction
    # This interaction identifies regimes where volume validates price moves
    price_vol_flow = CORR(ret, val, 20)

    # 4. Multi-factor Alpha construction (Linear combination)
    # Combining features with linear scaling to avoid excessive tail sensitivity
    # Adding liquidity-adjustment to bias towards higher-liquidity/lower-risk names
    raw_signal = vwap_pressure * (1 + price_vol_flow) - 0.5 * liq_factor

    # 5. Temporal smoothing (45-day window)
    # Increased window to 45 to reduce turnover and align with holding periods
    # Satisfies the turnover_reg and reduces churn for the beta-neutral book
    smoothed_signal = DECAYLINEAR(raw_signal, 45)

    # 6. Final normalization for beta-neutral projection
    # Using ZSCORE(RANK) ensures the cross-section is well-behaved for projection
    return ZSCORE(RANK(smoothed_signal))