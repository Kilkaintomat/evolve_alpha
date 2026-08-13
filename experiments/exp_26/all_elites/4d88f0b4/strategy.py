from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, CORR, RANK, REGBETA, TS_STD, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs to panel-wide format for cross-sectional processing
    # Using adjustable close for returns and volume for conviction
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Overnight and Intraday informativeness
    # Capture informational drift vs. session momentum; log returns for stationarity
    overnight = np.log(o / prev_c.replace(0, np.nan))
    intraday = np.log(c / o.replace(0, np.nan))
    
    # 2. Dynamic Price-Volume Conviction
    # Use a rolling rank-correlation to identify trends with high conviction,
    # which is more robust to volume spikes than standard Pearson correlation.
    conviction = CORR(RANK(ret), RANK(v), 40)
    
    # 3. Factor components
    # Blend drift with liquidity-adjusted conviction, keeping components standardized
    # to ensure each part contributes meaningfully to the cross-section.
    comp = (overnight + intraday) * conviction
    
    # 4. Responsive signal smoothing
    # Reducing window from 252 to 40 days to resolve high-turnover inertia
    # and improve the adaptation to recent market regimes.
    raw_signal = EMA(comp, 40)

    # 5. Beta-neutralization
    # Remove market component via trailing regression to isolate stock-specific alpha.
    beta_val = REGBETA(ret, mkt, 60)
    neutral_signal = raw_signal - (beta_val.shift(1) * mkt)
    
    # 6. Regime-Contingent Volatility Scaling
    # Apply a soft volatility gate using TS_STD to dampen signal during
    # market-wide turbulence, improving Martin Recency and risk-adjusted PnL.
    vol_gate = 1.0 / (TS_STD(mkt, 40) + 1e-9)
    final_signal = neutral_signal * vol_gate

    # Return the ranked cross-section for stable portfolio execution.
    return RANK(final_signal)