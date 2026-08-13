from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data components
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure: VWAP-Close pressure to capture execution friction
    # Using ZSCORE to normalize pressure across the cross-section
    vwap_pressure = ZSCORE((vwap - c) / (c + 1e-9))

    # 2. Liquidity: Volume-price interaction as a proxy for turnover dynamics
    # Rank-based normalization prevents extreme values in illiquid stocks
    illiquidity = abs(ret) / (val + 1e-9)
    liquidity_signal = -RANK(TS_MEAN(illiquidity, 20))

    # 3. Macro-Regime Conditioning: USDRUB trend as an exogenous dampener
    # Aligning signal direction with the larger FX-market trend captures regime robustness
    macro_regime = np.sign(usdrub / usdrub.shift(63) - 1.0)

    # 4. Composite signal construction
    # Combined signals focus on pressure, institutional participation, and macro-alignment
    raw_signal = (vwap_pressure + liquidity_signal) * macro_regime

    # 5. Final smoothing for turnover regularization
    # Reduced window to 12 to increase signal velocity while maintaining rank stability
    return DECAYLINEAR(ZSCORE(raw_signal), 12)