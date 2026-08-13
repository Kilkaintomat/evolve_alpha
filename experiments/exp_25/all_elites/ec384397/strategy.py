from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MEAN, TS_STD, DECAYLINEAR, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack necessary market data
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Value volume shock (normalized interest)
    avg_val = TS_MEAN(val, 60)
    vol_shock = val / (avg_val + 1e-9)

    # 2. Amihud liquidity filter: penalize illiquid names
    # Higher illiquidity = higher impact costs, filter for names with lower Amihud
    amihud = abs(ret) / (val + 1e-9)
    liq_filter = (1.0 - RANK(amihud))

    # 3. Macro-Conditioning: Volatility-weighted USD regime drift
    # More stable trends (lower vol) get higher weight in regime signal
    usdrub_drift = usdrub - usdrub.shift(60)
    usdrub_vol = TS_STD(usdrub_drift, 60)
    macro_regime = SIGN(usdrub_drift / (usdrub_vol + 1e-9))

    # 4. Integrate signals via multiplicative interaction
    # Vol_shock identifies momentum/liquidity, liq_filter gates by microstructure, macro_regime filters by currency exposure
    raw_alpha = vol_shock * liq_filter * macro_regime

    # 5. Persistence Enforcement: Increase decay to 120 to optimize turnover costs
    # This forces a slower, lower-churn ranking, better suited to the 0.0025 turnover penalty
    smoothed_alpha = DECAYLINEAR(raw_alpha, 120)

    # Return final rank
    return RANK(smoothed_alpha)