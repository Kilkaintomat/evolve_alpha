from __future__ import annotations
import pandas as pd
from helper import SHIFT, RANK, DECAYLINEAR, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary price, volume, and market data for signal construction
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Volume-Weighted Price Momentum (20-day)
    # Captures price trends validated by significant volume
    price_ret = (c - SHIFT(c, 20)) / (SHIFT(c, 20) + 1e-9)
    vol_weight = v / TS_MEAN(v, 20)
    vol_weighted_momentum = price_ret * vol_weight
    
    # 2. Price Pressure (Liquidity-Microstructure Signal)
    # Measures divergence from VWAP to detect potential mean reversion or momentum exhaustion
    pressure = (c - vwap) / (vwap + 1e-9)
    
    # 3. Combine base signals and apply smoothing
    # Using DECAYLINEAR to prioritize recent information while maintaining a stable horizon
    raw_signal = vol_weighted_momentum - RANK(pressure)
    smoothed_signal = DECAYLINEAR(raw_signal, 20)
    
    # 4. Market-Beta Residualization
    # Ensure the factor isolates idiosyncratic skill by removing market-correlated components
    # REGBETA captures the sensitivity to IMOEX, and we subtract the market-linked part
    beta = REGBETA(smoothed_signal, mkt, 252)
    residual_signal = smoothed_signal - (beta * mkt)
    
    # Return the cross-sectional rank to normalize for the long-only book harness
    return RANK(residual_signal)