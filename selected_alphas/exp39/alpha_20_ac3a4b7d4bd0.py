from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core fields for cross-sectional and time-series analysis
    # Using adj_close for returns and ruble value for conviction filtering
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    c = panel["close"].unstack("secid")
    o = panel["open"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    val = panel["value"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    brent = panel["brent"].unstack("secid")

    # 1. Advanced Idiosyncratic Isolation
    # Use a reactive 30-bar beta for residualization to capture hourly regime shifts
    beta_mkt = SHIFT(REGBETA(ret, mkt_ret, 30), 1)
    idio_ret = ret.sub(beta_mkt.mul(mkt_ret, axis=0), axis=0)
    
    # Decouple idiosyncratic returns from Brent oil moves using log returns
    brent_ret = DELTA(LOG(brent), 1)
    beta_brent = SHIFT(REGBETA(idio_ret, brent_ret, 30), 1)
    pure_idio_ret = idio_ret.sub(beta_brent.mul(brent_ret, axis=0), axis=0)
    
    # Idiosyncratic momentum component (10-bar mean)
    idio_signal = ZSCORE(TS_MEAN(pure_idio_ret, 10))

    # 2. Stabilized Intraday Skew Reversal
    # Normalizing VWAP position relative to high-low range with a volatility buffer
    range_buffer = 0.1 * TS_MEAN(h - l, 50)
    intra_skew = (h + l - 2 * vwap) / (h - l + range_buffer + 1e-8)
    skew_signal = ZSCORE(EMA(intra_skew, 10))

    # 3. Conviction-Weighted Overnight Gaps
    # Scaling gaps by trailing volatility and relative ruble value conviction
    overnight_ret = (o / SHIFT(c, 10)) - 1.0
    vol_2d = TS_STD(ret, 20)
    val_conviction = TS_MEAN(val, 10) / (TS_MEAN(val, 50) + 1e-6)
    gap_signal = ZSCORE((overnight_ret / (vol_2d + 1e-6)) * val_conviction)
    
    # 4. Liquidity Shock Mechanism (New)
    # Captures price moves occurring on abnormal volume surges
    vol_shock = val / (TS_MEAN(val, 40) + 1e-6)
    shock_signal = ZSCORE(vol_shock * SIGN(ret))

    # 5. Composite Alpha Synthesis
    # Integrating mechanisms with adjusted weights for broader diversification
    # Reduced gap weight slightly to accommodate the shock signal
    combined = (0.6 * idio_signal) + (0.7 * skew_signal) + (0.9 * gap_signal) + (0.5 * shock_signal)

    # 6. Decay-Aligned Smoothing and Tail Polarization
    # Increased window to 40 bars to address [turnover_regularization] and [intraday_decay]
    # m=1 provides linear decay, reducing the impact of stale information from 2+ days ago
    polarized = SIGNEDPOWER(combined, 1.5)
    smoothed_alpha = SMA_CN(polarized, 40, 1)
    
    # Final cross-sectional ranking for the B2 decision engine
    # Re-ZSCORE before rank to ensure distribution stability after smoothing
    return RANK(ZSCORE(smoothed_alpha))