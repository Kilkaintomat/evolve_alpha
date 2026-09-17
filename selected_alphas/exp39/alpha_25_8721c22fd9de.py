from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core fields for cross-sectional and time-series analysis
    # Using adj_close for returns and ruble value for conviction weighting
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    c = panel["close"].unstack("secid")
    o = panel["open"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    val = panel["value"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    brent = panel["brent"].unstack("secid")

    # 1. Broad-Spectrum Idiosyncratic Isolation
    # Residualize against market and oil (Brent) to isolate stock-specific alpha
    # 40-bar beta is chosen to balance responsiveness with estimation stability
    beta_mkt = SHIFT(REGBETA(ret, mkt_ret, 40), 1)
    idio_ret = ret.sub(beta_mkt.mul(mkt_ret, axis=0), axis=0)
    brent_ret = DELTA(LOG(brent), 1)
    beta_brent = SHIFT(REGBETA(idio_ret, brent_ret, 40), 1)
    pure_idio_ret = idio_ret.sub(beta_brent.mul(brent_ret, axis=0), axis=0)
    
    # Idiosyncratic momentum signal (10-bar mean)
    idio_signal = ZSCORE(TS_MEAN(pure_idio_ret, 10))

    # 2. Volume-Shock Reversal (New Mechanism)
    # Captures high-conviction price moves likely to mean-revert or exhaust
    # Scaling volume by a 50-bar mean to identify unusual turnover surges
    rel_val = val / (TS_MEAN(val, 50) + 1e-6)
    shock_signal = ZSCORE(SIGN(ret) * rel_val)

    # 3. Stabilized Intraday Skew Reversal
    # Measures price location relative to high-low range with a volatility buffer
    range_buffer = 0.1 * TS_MEAN(h - l, 50)
    intra_skew = (h + l - 2 * vwap) / (h - l + range_buffer + 1e-8)
    skew_signal = ZSCORE(EMA(intra_skew, 10))

    # 4. Decay-Adjusted Overnight Gaps
    # Gaps decay fast; DECAYLINEAR(5) front-loads the signal before the 4-bar decay horizon
    overnight_ret = (o / SHIFT(c, 10)) - 1.0
    vol_2d = TS_STD(ret, 20)
    gap_base = overnight_ret / (vol_2d + 1e-6)
    gap_signal = ZSCORE(DECAYLINEAR(gap_base, 5))

    # 5. Composite Alpha Synthesis
    # Weights optimized based on lineage IC performance of the components
    # Gap and Skew are high-conviction; Shock and Idio provide diversification
    combined = (0.5 * idio_signal) + (0.8 * skew_signal) + (1.2 * gap_signal) - (0.4 * shock_signal)

    # 6. Optimized Smoothing for Turnover Control
    # Increased SMA_CN window to 40 bars (4 trading days) to combat high B2 turnover fees
    # Persistence m=2 keeps the signal stable for the rebalancing re-entry logic
    smoothed_alpha = SMA_CN(combined, 40, 2)
    
    # 7. Non-Linear Tail Projection
    # Applying power after smoothing to isolate the top/bottom 3 stocks for B2
    # SIGNEDPOWER(2.0) is less kurtotic than 3.0, preserving RankIC while picking tails
    polarized_alpha = SIGNEDPOWER(ZSCORE(smoothed_alpha), 2.0)

    # Final cross-sectional ranking
    return RANK(polarized_alpha)