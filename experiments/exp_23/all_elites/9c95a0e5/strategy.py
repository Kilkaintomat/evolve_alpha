from __future__ import annotations
import pandas as pd
from helper import IMAX, TS_STD, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary price, volume, and market data for residualization
    # Unstacking ensures cross-sectional alignment for calculation
    h = panel['high'].unstack('secid')
    c = panel['close'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # Calculate raw recency of the high over 30 bars (shorter horizon for better decay)
    # Alpha158-style feature to capture breakout recency
    raw_signal = IMAX(h, 30) / 30
    
    # Normalize by trailing volatility to dampen high-noise regimes
    # volatility-adjustment helps avoid over-exposure during panics
    vol_adj = raw_signal / (TS_STD(h, 60) + 1e-12)
    
    # Residualize against the market to isolate idiosyncratic alpha
    # REGBETA captures the sensitivity to IMOEX, ensuring beta-neutrality
    beta = REGBETA(ret, mkt, 250)
    residuals = ret - beta.shift(1) * mkt
    
    # Use relative volume as a filter to ensure signal robustness
    # This forces the factor to lean into liquid, high-conviction moves
    rel_vol = vol / vol.rolling(60).mean()
    
    # Combine the volatility-adjusted breakout with residualized returns and volume validation
    # This weighted composite stabilizes the factor and drives the beta-residual return
    final_factor = vol_adj * residuals.rolling(20).mean() * rel_vol
    
    return final_factor