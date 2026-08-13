from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, REGBETA, EMA, DECAYLINEAR, TS_RANK, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core primitives
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure Alpha: Decomposing return into intraday and overnight
    # Captured as independent sources of information drift
    overnight = (o / c.shift(1)) - 1.0
    intraday = (c / o) - 1.0

    # 2. Liquidity penalty using a 20-day median turnover to avoid slippage
    # Normalized by rank to keep the distribution stable cross-sectionally
    liq_factor = 1.0 / (1.0 + RANK(turnover.rolling(20).median()))

    # 3. Alpha Synthesis: Use shorter horizon DECAYLINEAR (15) to reduce signal lag
    # Components are blended and weighted by liquidity
    raw_signal = (DECAYLINEAR(overnight, 15) + DECAYLINEAR(intraday, 15)) * liq_factor

    # 4. Beta Neutralization: Isolate firm-specific idiosyncratic alpha component
    # Using a standard 60-day window for robust beta estimation
    beta = REGBETA(ret, mkt, 60)
    resid = raw_signal - (beta.shift(1) * mkt)

    # 5. Volatility Scaling: Parkinson range for individual tail-risk assessment
    # Parkinson vol better captures the intraday volatility regime than standard deviation
    log_range = np.log(h / (l + 1e-9))
    parkinson_vol = (log_range**2).rolling(20).mean().pow(0.5)
    
    # Final signal output normalized by individual Parkinson risk
    final_signal = resid / (1.0 + parkinson_vol)

    # Ensure output is cross-sectionally ranked for the B2 projection
    return RANK(final_signal)