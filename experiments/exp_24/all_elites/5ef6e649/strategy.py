from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Microstructure: Normalized overnight gap signal
    prev_c = c.shift(1)
    overnight_gap = ZSCORE(np.log((o / (prev_c + 1e-9)).clip(0.9, 1.1)))

    # 2. Path Quality: Parkinson-vol-normalized trend consistency
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    parkinson = log_range.rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Microstructure: Corwin-Schultz spread proxy
    beta_cs = (np.log(high / (low + 1e-9))**2).rolling(20).sum()
    spread = (2 * (np.exp(np.sqrt(beta_cs)) - 1)) / (1 + np.exp(np.sqrt(beta_cs)))
    liquidity_factor = RANK(-spread)

    # 4. Lead-lag mechanism: Correlation of asset ret to lagged market return
    # Captures stock-specific sensitivity to market momentum lag (new mechanism)
    lead_lag = REGBETA(ret, mkt_ret.shift(1), 60)

    # 5. Signal Synthesis: Combined trend, gap, liquidity, and lead-lag
    raw_signal = (0.25 * trend_consistency + 0.25 * overnight_gap + 0.25 * liquidity_factor + 0.25 * RANK(lead_lag))

    # 6. Smoothing: Reduced window (90) to improve signal timeliness and reduce turnover churn
    smoothed_signal = DECAYLINEAR(raw_signal, 90)

    # 7. Regime Filter: Market trend normalization
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    mkt_mom = mkt_ret.rolling(20).mean()
    regime_mask = (mkt_mom / mkt_vol).clip(-2, 2) / 2.0
    
    final_signal = smoothed_signal * regime_mask

    return RANK(final_signal)