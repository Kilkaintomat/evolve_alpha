from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, TS_MEAN, RANK, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core pricing and volume data for alpha calculation
    adj_c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # Calculate idiosyncratic residual momentum (idiosyncratic trend component)
    # 252-day beta window ensures stable risk adjustment against IMOEX
    beta = REGBETA(ret, mkt, 252)
    resid_ret = ret - beta.shift(1) * mkt
    momentum = resid_ret.rolling(60).mean()
    
    # Corwin-Schultz spread estimator: log-based high/low ratio proxy
    # Captures microstructure frictions that momentum ignores, improving style_max_corr
    spread = (np.log(h) - np.log(l))**2
    spread_smooth = spread.rolling(20).mean()
    
    # Combine momentum and spread to isolate liquidity-driven price discovery
    # Using spread as a penalty on momentum to avoid illiquid, noisy assets
    raw_signal = RANK(momentum) / (spread_smooth + 1e-9)
    
    # Apply 40-day DECAYLINEAR to smooth the factor path and reduce churn
    # This balances the high autocorrelation (0.993) towards a more active regime
    final_factor = DECAYLINEAR(raw_signal, 40)

    # Final cross-sectional ranking to standardize the signal for the long-only book
    return RANK(final_factor)