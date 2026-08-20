from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data: use adj_close for returns and volume for liquidity strain
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure Signal: Improved volatility-adjusted spread proxy (Parkinson)
    # Captures liquidity frictions; window 20 is industry-standard for intra-day range volatility.
    range_vol = (np.log(h / (l + 1e-9))**2).rolling(20).mean()
    spread_proxy = (h - l) / (c + 1e-9) / (range_vol + 1e-9)

    # 2. Liquidity Alpha: Amihud-style strain to diversify away from pure reversal
    # SIGNEDPOWER dampens extreme liquidity outliers to improve signal stability.
    liquidity_strain = SIGNEDPOWER(ret.abs() / (val + 1e-9), 0.5)

    # 3. Overnight Gap: Captures information leakage; normalized by sign of daily return
    # Helps separate overnight structural alpha from intraday noise.
    gap_signal = ((c.shift(1) / (o + 1e-9)) - 1.0) * np.sign(ret)

    # 4. Composite Alpha: Combine microstructure, liquidity strain, and gap behavior
    # Use weights that normalize components via ZSCORE to avoid scale dominance.
    raw_alpha = -0.3 * ZSCORE(spread_proxy) + 0.3 * ZSCORE(liquidity_strain) + 0.4 * ZSCORE(gap_signal)

    # 5. Market Neutralization: 21-day window for adaptive beta-residualization
    # Fast estimation window helps the signal adapt to short-term market regime shifts.
    beta = REGBETA(raw_alpha, mkt_ret, 21)
    res_alpha = raw_alpha - beta.shift(1) * mkt_ret

    # 6. Smoothing and Ranking: 60-bar DECAYLINEAR significantly reduces churn
    # Aligns signal persistence with structural anomalies rather than noise.
    smoothed = DECAYLINEAR(res_alpha, 60)
    
    return RANK(smoothed)