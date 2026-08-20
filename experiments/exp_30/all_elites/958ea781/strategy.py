from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, RANK, ZSCORE, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking input data to wide format for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # Calculate Amihud liquidity (abs return / value) to identify stocks with higher market impact.
    # Using 60 bars (approx 6 trading weeks) for stability against daily microstructure noise.
    amihud = TS_MEAN(ret.abs() / (val + 1e-9), 60)

    # Calculate USDRUB trend as a macro conditioning factor.
    # A positive macro trend (rising FX) may shift liquidity preferences.
    macro_trend = (usdrub - usdrub.shift(60)) / (usdrub.shift(60) + 1e-9)

    # Combine the liquidity measure with the macro regime.
    # We invert the Amihud ranking because higher liquidity (lower Amihud) typically correlates with stable performance.
    # We multiply by the macro trend to tilt the factor based on the prevailing FX environment.
    factor = RANK(amihud) * (-1.0) * ZSCORE(macro_trend)

    # Apply ZSCORE to normalize cross-sectionally, ensuring the factor remains centered with unit variance.
    return ZSCORE(factor)