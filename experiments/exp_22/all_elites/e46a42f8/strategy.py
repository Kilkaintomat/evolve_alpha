from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for cross-sectional processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Using raw rank to capture daily dispersion without smoothing noise
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(hl_ratio)

    # 2. Dynamic Volatility: Parkinson range stability
    # Extended windows to 126 days for a more robust baseline
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term = EMA(park, 20) / (EMA(park, 126) + 1e-9)

    # 3. Residual Trend: Beta-neutral momentum using 126-day window for stability
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9))

    # 4. Lottery Effect: Penalty for speculative bubbles (long 126d window)
    lottery = RANK(TS_MAX(ret, 126))

    # 5. Vol-Volume Interaction: Style diversification with 60-day turnover baseline
    vol_int = RANK(TS_STD(ret, 20) * (vol / TS_MEAN(vol, 60)))

    # 6. Composite Signal construction
    # Lowered lottery weight to reduce drawdown inconsistency
    raw_signal = (0.4 * trend + 0.3 * vol_int - 0.2 * cs_spread - 0.1 * lottery) * (1.0 / (vol_term.pow(0.5) + 1e-9))

    # 7. Final Ranking: Return cross-sectional ranks
    # No additional smoothing to preserve information density while relying on extended windows above
    return RANK(raw_signal)