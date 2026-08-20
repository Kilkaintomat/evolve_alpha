from __future__ import annotations
import pandas as pd
from helper import EMA, ZSCORE, TS_SUM, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core data buffers
    close = panel['close'].unstack('secid')
    adj_close = panel['adj_close'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')  # Macro regime proxy

    # Calculate volume-weighted price momentum over 20 days
    # Using volume weighting to ensure liquidity-filtered alpha capture
    ret = (adj_close / SHIFT(adj_close, 1)) - 1.0
    volume_weighted_ret = ret * volume
    momentum = EMA(volume_weighted_ret.rolling(20).mean(), span=10)

    # Incorporate macro regime bias: scale momentum by 1-day USDRUB return trend
    # This shifts the focus toward regime-compliant stocks (alpha-macro alignment)
    macro_trend = usdrub.pct_change(5).rolling(20).mean()
    factor = momentum * macro_trend

    # Apply cross-sectional ZSCORE to ensure robust ranking across the universe
    # Final normalization stabilizes the signal for the portfolio construction harness
    return ZSCORE(factor)