from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, RANK, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, volume, and exogenous macro data as wide frames (begin x secid)
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    usd = panel['usdrub'].unstack('secid')
    
    # Calculate microstructure pressure: Deviation of closing price from VWAP
    # This captures short-term mean reversion or momentum tendencies under volume load
    pressure = (close - vwap) / (vwap + 1e-6)
    
    # Normalize volume to relative scale (turnover-based) to ensure liquidity-weighting
    # We use a 20-day mean to generate a stationary relative volume metric
    vol_rel = volume / TS_MEAN(volume, 20)
    
    # Calculate liquidity-weighted momentum signal
    # Combining pressure and relative volume highlights trends supported by capital flow
    alpha_raw = pressure * vol_rel
    
    # Smooth the raw signal using DECAYLINEAR to ensure persistence and reduce daily churn
    # A 20-day window matches the typical mean-reversion/momentum horizons of the market
    smoothed_alpha = DECAYLINEAR(alpha_raw, 20)
    
    # Macro-conditioning: Multiply by the 20-day trend of USDRUB
    # This forces the factor to lean into regimes where FX-driven trends dominate price movement
    usd_delta = (usd - usd.shift(20)) / usd.shift(20).abs()
    
    # Final signal is a cross-sectional ranking of the conditioned, smoothed trend
    # This ensures market-neutrality (ranking) while capturing macro-macro-linked microstructure alpha
    return RANK(smoothed_alpha * usd_delta)