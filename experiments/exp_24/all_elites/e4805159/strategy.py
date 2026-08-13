from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Normalized overnight gap signal captures jump risk (120d window)
    prev_c = c.shift(1)
    overnight_gap = ZSCORE(np.log((o / (prev_c + 1e-9)).clip(0.9, 1.1)))

    # 2. Path Quality: Parkinson-vol-normalized trend consistency (120d alignment)
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    parkinson = log_range.rolling(120, min_periods=40).mean()
    trend_consistency = RANK(RSQUARE_T(c, 120) / (parkinson + 1e-9))

    # 3. Institutional Flow: VWAP-to-Close deviation as a proxy for accumulation
    vwap_pressure = RANK((vwap - c) / (c + 1e-9))

    # 4. Liquidity: Amihud volatility-to-volume ratio penalty
    amihud = (ret.abs() / (val + 1e-9)).rolling(120, min_periods=40).mean()
    liquidity_factor = RANK(-amihud)

    # 5. Regime Filter: Linear clipped market momentum filter to avoid signal dropout
    mkt_mom = mkt_ret.rolling(120).mean() / (mkt_ret.rolling(120).std() + 1e-9)
    regime_mask = mkt_mom.clip(-1.0, 1.0)

    # 6. Signal Synthesis: Combining trend, gap, pressure, and liquidity
    raw_signal = (0.3 * trend_consistency + 0.2 * overnight_gap + 0.25 * vwap_pressure + 0.25 * liquidity_factor)

    # 7. Beta Residualization: Neutralize market-beta influence
    beta = REGBETA(raw_signal, mkt_ret, 250)
    beta_neutral_signal = raw_signal - beta.shift(1) * mkt_ret

    # 8. Adaptive Smoothing: 120d DECAYLINEAR for improved persistence and lower turnover
    smoothed_signal = DECAYLINEAR(beta_neutral_signal, 120) * regime_mask

    # Final cross-sectional rank for stable long-only book participation
    return RANK(smoothed_signal)