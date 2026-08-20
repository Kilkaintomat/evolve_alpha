from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for vectorised operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    cp = panel['close'].unstack('secid').shift(1)
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Microstructure: Combined Intraday and Overnight signals
    # Capture momentum/gap information diffusion
    vwap_pressure = (c / vwap) - 1
    gap = (o / cp) - 1
    
    # 2. Parkinson Volatility: robust measure of daily range dispersion
    # Stability in the denominator reduces signal noise and drawdown
    log_range = (np.log(high / low)**2) / (4 * np.log(2))
    vol_adj = TS_MEAN(log_range, 60).pow(0.5)

    # 3. Liquidity-conditioned mechanism: Amihud-style reversal proxy
    # Interaction between return volatility and volume to capture liquidity risk
    # Lower liquidity (higher Amihud) increases the reversal signal strength
    amihud = ((high / low) - 1) / (vol + 1e-9)
    
    # 4. Hybrid Signal Construction
    # Combine pressure components with liquidity conditioning and volatility scaling
    # Scaling by amihud emphasizes reversals in illiquid names
    raw_signal = ((vwap_pressure + gap) * amihud) / (vol_adj + 1e-6)

    # 5. Signal Smoothing: 60-bar DECAYLINEAR
    # Increased from 40 to 60 to aggressively reduce churn and stabilize beta-neutral book
    smoothed = DECAYLINEAR(raw_signal, 60)

    # FINAL: Cross-sectional stability for beta-neutral projection
    # ZSCORE of RANK maintains a uniform distribution for B2 book construction
    return ZSCORE(RANK(smoothed))