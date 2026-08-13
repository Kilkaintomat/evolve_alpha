from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, REGBETA, TS_STD, DECAYLINEAR, SIGNEDPOWER, CORR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector operations across secid
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Intraday Momentum vs Overnight Gap
    # Capture short-term drift divergence between trading sessions
    overnight = (o / c.shift(1)) - 1.0
    intraday = (c / o) - 1.0
    conviction = CORR(intraday, v, 20)
    raw_mom = (intraday + overnight) * conviction

    # 2. Corwin-Schultz spread estimator for liquidity
    # Provides a measure of bid-ask spread based on daily price ranges
    high_low_sq = (np.log(h / l)) ** 2
    beta_cs = high_low_sq.rolling(2).mean() # simplified range-based spread proxy
    gamma = np.sqrt(beta_cs) / (3 - 2 * np.sqrt(2))
    alpha_cs = (np.sqrt(2 * beta_cs) - np.sqrt(beta_cs)) / (3 - 2 * np.sqrt(2)) - np.sqrt(beta_cs / (3 - 2 * np.sqrt(2)))
    cs_spread = 2 * (np.exp(alpha_cs) - 1) / (1 + np.exp(alpha_cs))
    liq_tilt = 1.0 / (1.0 + RANK(cs_spread.rolling(20).mean()))

    # 3. Aggressive smoothing to reduce turnover fees
    # DECAYLINEAR(90) reduces churn significantly compared to prior 40-bar windows
    # SIGNEDPOWER maintains signal monotonicity while dampening noise magnitude
    signal = DECAYLINEAR(SIGNEDPOWER(raw_mom * liq_tilt, 1.5), 90)
    
    # 4. Beta-Neutralization
    # Isolate idiosyncratic alpha by removing market exposure with 60-day lag
    beta = REGBETA(ret, mkt, 60)
    neutral_alpha = signal - (beta.shift(1) * mkt)
    
    # 5. Volatility-relative scaling
    # Use TS_STD(ret, 20) for idiosyncratic risk normalization
    vol_gate = 1.0 / (TS_STD(neutral_alpha, 60) + 1e-9)
    final_alpha = neutral_alpha * vol_gate
    
    # Return cross-sectional ranking for the beta-neutral long-short book
    return RANK(final_alpha)