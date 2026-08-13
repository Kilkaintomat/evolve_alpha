from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, RANK, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for vectorized cross-sectional computation
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Mean reversion using volume-weighted VWAP divergence
    # Using rank-based scaling to ensure robust cross-sectional distribution
    pressure = ((close / (vwap + 1e-9)) - 1.0)
    volume_norm = volume / (EMA(volume, 60) + 1e-9)
    rev_signal = -1.0 * pressure * volume_norm

    # 2. Trend: 120-day EMA for persistent alpha with lower churn
    trend = EMA(ret, 120)

    # 3. Macro-Regime: Sign-sensitive USDRUB adjustment
    # Using sign of trend rather than absolute volatility improves directional adaptation
    fx_change = (usdrub / usdrub.shift(20)) - 1.0
    regime_gate = np.sign(fx_change)

    # 4. Volatility Normalization: Parkinson-based range scaling for risk-adjusted ranking
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_dampener = 1.0 / (1.0 + RANK(parkinson))

    # 5. Composite Alpha Synthesis
    # Combine trend and reversion with regime-gate and risk-dampening
    raw_signal = (0.6 * RANK(trend) + 0.4 * RANK(rev_signal)) * regime_gate * vol_dampener

    # Final cross-sectional RANK to maintain stable distribution and simplify beta-neutral projection
    return RANK(raw_signal)