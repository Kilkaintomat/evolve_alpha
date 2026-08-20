from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, ZSCORE, DECAYLINEAR, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives
    ret = panel['ret'].unstack('secid')
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    # Calculate Amihud-style illiquidity proxy for liquidity-conditioned alpha
    # High return per unit volume indicates liquidity-constrained price discovery
    amihud = ret.abs() / (vol + 1e-9)
    
    # 1. Microstructure Pressure: Divergence of Price from VWAP
    # Captures mean reversion pressure; normalized by price to handle scales
    pressure = (close - vwap) / (close + 1e-9)
    
    # 2. Institutional Conviction: Liquidity-weighted trend
    # Uses EMA to maintain sensitivity to recent market regime shifts
    trend = EMA(ret * vol, 20) / (EMA(vol, 20) + 1e-9)
    
    # 3. Non-linear Volatility Scaling
    # Replaced risk_gate with SIGNEDPOWER to better handle tail-risk in the signal
    asset_risk = ret.rolling(20).std()
    risk_weight = SIGNEDPOWER(1.0 / (1.0 + asset_risk), 1.5)
    
    # 4. Signal Synthesis: Combine pressure, trend, and liquidity pressure
    # The interaction of these components strengthens the alpha mechanism
    raw_signal = (-RANK(pressure) + RANK(trend) - 0.5 * RANK(amihud)) * risk_weight
    
    # 5. Smoothing: Apply DECAYLINEAR to balance turnover and persistence
    # Adjusted to 30d to improve recency performance while keeping turnover manageable
    smoothed_signal = DECAYLINEAR(raw_signal, 30)
    
    # 6. Final Normalization
    # ZSCORE keeps the factor cross-sectionally stable for B2 projection
    return ZSCORE(smoothed_signal)