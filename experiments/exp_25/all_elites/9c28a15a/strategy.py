from __future__ import annotations
import pandas as pd
from helper import RANK, EMA, TS_MEAN, TS_STD, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core extracted components for microstructure analysis
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Microstructure signal: VWAP divergence captures execution pressure
    # Using 120 days for EMA smoothing to force lower turnover and improve consistency
    vwap_divergence = (close - vwap) / (close + 1e-9)
    
    # 2. Abnormal volume: identify liquidity shocks that often precede mean reversion
    # Divide by 60-day mean turnover to normalize for stock-specific liquidity
    vol_shock = volume / (TS_MEAN(volume, 60) + 1e-9)
    
    # 3. Volatility normalization: Parkinson range to adjust for intraday vol-of-vol
    # Helps scale signals for stocks with differing volatility profiles
    parkinson_vol = (high - low) / (close + 1e-9)
    
    # 4. Macro conditioning: Brent trend sign to adapt to energy-sector regime
    # The sign of the 60-day delta determines the regime multiplier
    brent_trend = SIGN(brent - EMA(brent, 60))
    
    # Construct the primary alpha factor
    # Fusing divergence, vol-shock, and volatility scaling, then smoothed for stability
    raw_signal = (vwap_divergence * vol_shock) / (parkinson_vol + 1e-9)
    alpha = brent_trend * EMA(raw_signal, 120)
    
    # Return cross-sectional rank for stable long-only book selection
    return RANK(alpha)