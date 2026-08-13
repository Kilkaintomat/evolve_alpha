from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, EMA, RANK, SHIFT, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    value = panel['value'].unstack('secid')

    # 1. Macro-Regime Conditioning: Use USDRUB trend to modulate signal sign
    # This helps improve performance consistency across different macro regimes
    usdrub_trend = (usdrub / usdrub.shift(60)) - 1.0
    regime_gate = np.sign(usdrub_trend)

    # 2. Beta-Neutral Residual Calculation: Focus on idiosyncratic alpha
    # Using 252-day regression window to isolate stock-specific price paths
    beta = REGBETA(ret, mkt_ret, 252)
    residual = ret - beta.shift(1) * mkt_ret

    # 3. Cross-sectional Lead-Lag: Capture information diffusion
    # Interaction of today's market move with yesterday's idiosyncratic return
    lead_lag = residual.shift(1) * mkt_ret

    # 4. Volume-weighted pressure: Proxy for conviction
    # Normalize by turnover to prevent high-conviction small-cap noise
    pressure = residual * ZSCORE(value)

    # 5. Composite Mechanism
    # Combine lead-lag with pressure and gate by regime
    raw_signal = (pressure + 0.3 * lead_lag) * regime_gate

    # 6. Turnover reduction using aggressive smoothing
    # Extending EMA to 120 bars to ensure low churn while maintaining trend signal
    smoothed = EMA(raw_signal, 120)

    # Return final rank after standardization to ensure cross-sectional cross-section coverage
    return RANK(smoothed)