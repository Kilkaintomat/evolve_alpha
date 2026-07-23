from __future__ import annotations
import pandas as pd
from helper import RANK, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary components for price-volume interplay
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')  # Exogenous context, consistent per name

    # Calculate internal signal: price-vwap divergence as a liquidity-sensitive momentum proxy
    # This avoids the saturated simple price-momentum family by looking at execution efficiency
    divergence = close / vwap

    # Apply macro-regime conditioning: sign the factor by the trend of USDRUB (60-day window)
    # If FX is trending up, we bias the factor sign to capture macro-driven rotation
    macro_trend = usdrub.rolling(60).mean().diff(30).apply(lambda x: (x > 0).astype(float) * 2 - 1)
    
    # Smooth signal with a 90-day EMA to ensure the factor is 'slow and smooth' per requirements
    # This reduces churn and aligns with target turnover < 10x
    smoothed_signal = EMA(divergence, 90) * macro_trend

    # Perform cross-sectional rank normalization to stabilize the distribution
    # This ensures consistent top-K selection regardless of price-volatility regimes across stocks
    factor = RANK(smoothed_signal)

    return factor