from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    c = panel['close'].unstack('secid')
    op = panel['open'].unstack('secid')
    cp = c.shift(1)
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Gap vs Drift decomposition
    # Captures mean reversion tendencies across market sessions
    overnight = (op / cp - 1)
    intraday = (c / op - 1)
    
    # 2. Liquidity-conditioned drift using residualized returns
    # Residualized drift captures idiosyncratic strength, removing market-beta noise
    beta = REGBETA(ret, mkt, 60)
    resid = ret - (beta.shift(1) * mkt)
    drift = resid.rolling(20).sum()

    # 3. Microstructure: Liquidity-beta interaction
    # Captures sensitivity of stock volume to market liquidity shocks
    mkt_vol = vol.mean(axis=1)
    liq_beta = CORR(vol, mkt_vol, 20)

    # 4. Composite signal with non-linear rank interactions
    # Using RANK multiplication instead of additive summation to force conviction into signal tails
    raw_signal = RANK(overnight - intraday) * RANK(drift) * (1 + liq_beta)

    # 5. Temporal Smoothing: Apply 20-bar DECAYLINEAR
    # Responsive smoothing reduces turnover while allowing quicker alpha capture for beta-neutral book
    smoothed = DECAYLINEAR(raw_signal, 20)

    # Return ZSCORE of RANK to stabilize the cross-sectional distribution
    # Essential for beta-neutral projection and book risk management
    return ZSCORE(RANK(smoothed))