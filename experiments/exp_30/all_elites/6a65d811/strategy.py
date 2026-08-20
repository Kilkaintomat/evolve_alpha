from __future__ import annotations
import pandas as pd
from helper import RANK, TS_STD, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking columns to wide format for cross-sectional operations
    c = panel["close"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt = panel["mkt_ret"].unstack("secid")
    vol = panel["volume"].unstack("secid")
    
    # Calculate beta to residualize returns
    beta = REGBETA(ret, mkt, 250)
    beta_lagged = beta.shift(1)
    
    # Create beta-neutral return to focus on stock-specific alpha
    residual_ret = ret - beta_lagged * mkt
    
    # Use volume-weighted volatility as a liquidity-sensitive feature
    # This captures structural microstructure anomalies instead of pure price variance
    vol_feat = TS_STD(residual_ret, 50) * ZSCORE(vol.rolling(50).median())
    
    # Apply a continuous cross-sectional rank to stabilize the signal
    # Using RANK directly on the volatility-liquidity interaction
    return RANK(vol_feat)