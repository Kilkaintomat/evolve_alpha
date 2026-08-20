from __future__ import annotations
import pandas as pd
from helper import RANK, TS_MEAN, EMA, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vol = panel['value'].unstack('secid')
    
    # 1. Microstructure divergence: Close to VWAP
    # Measures institutional price pressure; divergence from VWAP signals accumulation/distribution trends.
    divergence = (c / (v + 1e-12)) - 1.0
    
    # 2. Short-term Reversal: 5-day return
    # Acts as a counterbalance to the slow divergence signal to reduce autocorrelation and improve signal decay.
    rev = ret.rolling(5).sum()
    
    # 3. Volume Conviction: Smoothed volume relative to its mean
    # Using a 60-day window to provide a stable, slow-moving liquidity baseline.
    vol_acc = vol / TS_MEAN(vol, 60)
    
    # 4. Hybrid Signal Construction
    # Divergence signal smoothed by DECAYLINEAR to prioritize recent conviction, 
    # then scaled by volume and adjusted by a partial reversal component.
    smoothed_div = DECAYLINEAR(divergence, 20)
    signal = smoothed_div * vol_acc - 0.5 * rev
    
    # 5. Beta-neutralization
    # Remove market-correlated components to ensure the ranking reflects pure alpha.
    beta = REGBETA(ret, mkt, 250)
    resid = signal - (beta.shift(1) * mkt)
    
    # Return the ranked cross-sectional factor
    return RANK(resid)