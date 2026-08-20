from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD, EMA, REGBETA, SIGNEDPOWER, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core pricing and volume inputs for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Idiosyncratic return extraction (30-day window for recent regime adherence)
    beta = REGBETA(ret, mkt_ret, 30)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Information Diffusion: Cross-sectional lead-lag mechanism (20-day correlation with lagged market)
    # Captures residual sensitivity to market moves with a lag, signaling diffusion bottlenecks
    lead_lag = CORR(res_ret, mkt_ret.shift(1), 20)

    # 3. Microstructure: VWAP pressure (Close vs VWAP) to capture liquidity-induced mispricings
    vwap_pressure = (vwap - c) / (c + 1e-9)

    # 4. Regime Mask: 120-day market volatility normalization
    # Standardizing market risk allows the factor to scale conviction during stable periods
    mkt_vol = TS_STD(mkt_ret, 120) + 1e-9
    regime = (mkt_ret.rolling(120).mean() / mkt_vol)

    # 5. Signal Synthesis: Combining diffusion and price-pressure with non-linear scaling
    # SIGNEDPOWER(x, 2) amplifies high-conviction outliers while suppressing noise
    raw_signal = 0.6 * SIGNEDPOWER(lead_lag, 2) + 0.4 * SIGNEDPOWER(vwap_pressure, 2)
    
    # 6. Smoothing and Filtering: Use 60-day decay to balance recency with turnover regularizer
    # Applying regime mask to ensure alpha is only captured when market signals are clear
    smoothed_signal = DECAYLINEAR(raw_signal, 60) * np.tanh(regime)

    # 7. Final Rank: Cross-sectional participation for the long-only book
    # RANK ensures we only hold the best relative performers in the liquid universe
    return RANK(smoothed_signal)