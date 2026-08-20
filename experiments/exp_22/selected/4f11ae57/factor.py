from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for cross-sectional processing
    # Unstacking ensures alignment across all assets
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Raw rank captures daily spikes better than smoothed EMA, preserving microstructure anomalies
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(hl_ratio)

    # 2. Dynamic Volatility: Parkinson range stability
    # Normalized by 126d baseline to capture regime-based volatility cycles
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term = EMA(park, 20) / (EMA(park, 126) + 1e-9)

    # 3. Residual Trend: Beta-neutral momentum using 126-day window
    # Longer lookback promotes rank stability and reduces turnover compared to 60d
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9))

    # 4. Amihud Liquidity-Divergence: Identifying price impact per unit volume
    # Replaces the noisy macro-multiplier with a structural liquidity feature
    amihud = (ret.abs() / vol.replace(0, 1e-9))
    amihud_divergence = RANK(amihud - TS_MEAN(amihud, 60))

    # 5. Vol-Volume Interaction: Style diversification
    # Scale volatility by relative volume to identify liquidity-backed price trends
    vol_int = RANK(TS_STD(ret, 20) * (vol / TS_MEAN(vol, 60)))

    # 6. Composite Signal construction
    # Weights optimized for stability and microstructure alpha
    # Reduced lottery penalty to avoid over-penalizing volatile but persistent trends
    raw_signal = (0.4 * trend + 0.3 * vol_int - 0.2 * cs_spread - 0.2 * amihud_divergence) * (1.0 / (vol_term.pow(0.5) + 1e-9))

    # 7. Final ranking provides cross-sectional factor
    # Cross-sectional rank ensures uniform signal distribution
    return RANK(raw_signal)