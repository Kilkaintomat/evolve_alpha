from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, ZSCORE, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    prev_close = close.shift(1)
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Residualized Return for beta-neutrality
    beta = REGBETA(ret, mkt_ret, 250)
    resid_ret = ret - beta.shift(1) * mkt_ret

    # 2. Institutional Flow Proxy: Multi-window correlation to capture structural trends
    # Long/short window combination balances responsiveness and persistence
    flow = CORR(resid_ret, val, 15) + 0.5 * CORR(resid_ret, val, 60)

    # 3. Microstructure: Gap vs Drift decomposition
    # Captured microstructure alpha via independent overnight and intraday components
    noise_decomp = (open_p / prev_close - 1) + (close / open_p - 1)

    # 4. Path Quality: Parkinson Range Volatility (10-day)
    # Use raw volatility dispersion to condition signal regimes rather than inverting it
    parkinson_vol = np.sqrt(np.log(high / (low + 1e-9))**2 / (4 * np.log(2))).rolling(10).mean()

    # 5. Composite Alpha Mechanism: Multiplicative interaction
    # Multiplicative interaction captures regime-dependent relationships between flow and microstructure
    # Conditioned by Parkinson volatility to prioritize low-noise alpha
    raw_signal = flow * noise_decomp * (1.0 / (1.0 + parkinson_vol))

    # 6. Temporal Smoothing: 60-bar EMA to manage turnover
    # Stabilizes ranking to keep turnover_reg low and rank_autocorr high
    smoothed = EMA(raw_signal, 60)

    # 7. Final Cross-Sectional Ranking
    # ZSCORE/RANK for optimal conditioning for beta-neutral projection
    return ZSCORE(RANK(smoothed))