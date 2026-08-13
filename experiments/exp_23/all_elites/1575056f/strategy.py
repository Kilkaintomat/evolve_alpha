from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, ZSCORE, TS_MEAN, TS_STD, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data components
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Microstructure: Corwin-Schultz spread estimator (2-day) as a liquidity friction proxy
    # Uses high/low ratios to infer the bid-ask spread; captures latent microstructure risk better than vol
    log_hl = np.log(h / (l + 1e-9))**2
    cs_spread = np.sqrt(log_hl) / (3 - 2 * np.sqrt(2)) - np.sqrt(log_hl.rolling(2).mean()) / (3 - 2 * np.sqrt(2))
    liq_friction = cs_spread.clip(0, None)
    
    # 2. Sentiment: Intraday gap behavior (overnight vs intraday)
    # Captures overnight news sentiment separate from intraday trend discovery
    gap = (o / c.shift(1)) - 1.0
    
    # 3. Residual Momentum: Idiosyncratic trend intensity (60-day)
    # Focuses on skill rather than market beta exposure
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    mom = DECAYLINEAR(resid_ret, 40)
    
    # 4. Construct synthetic alpha
    # Blend momentum and gap sentiment, penalized by liquidity friction
    raw_alpha = (mom + 0.5 * gap) - (1.5 * liq_friction)
    
    # 5. Volatility Cap: Scale by 5-day realized volatility to manage drawdown
    # Acts as a dynamic risk-gate during market stress
    vol_5d = TS_STD(ret, 5)
    capped_alpha = raw_alpha / (vol_5d + 1e-6)
    
    # 6. Final normalization and cross-sectional rank
    # Use RANK for stability in the long-only book
    return RANK(capped_alpha)