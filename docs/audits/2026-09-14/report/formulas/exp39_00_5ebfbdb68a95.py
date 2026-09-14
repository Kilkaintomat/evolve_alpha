from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core fields for cross-sectional and time-series analysis
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    c = panel["close"].unstack("secid")
    adj_c = panel["adj_close"].unstack("secid")
    o = panel["open"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    val = panel["value"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid").iloc[:, 0]
    brent = panel["brent"].unstack("secid").iloc[:, 0]
    ruonia = panel["ruonia"].unstack("secid").iloc[:, 0]

    # 1. Faster Triple-Neutral Idiosyncratic Momentum [residualization_expansion]
    # Shortening the REGBETA window to 40 bars to capture local regime shifts
    brent_ret = DELTA(LOG(brent + 1e-6), 1)
    ruonia_diff = DELTA(ruonia, 1)
    # SHIFT(1) is mandatory to prevent look-ahead bias in beta estimation
    beta_mkt = SHIFT(REGBETA(ret, mkt_ret, 40), 1)
    beta_brent = SHIFT(REGBETA(ret, brent_ret, 40), 1)
    beta_ruo = SHIFT(REGBETA(ret, ruonia_diff, 40), 1)
    
    # Isolate idiosyncratic return by removing market, oil, and interest rate sensitivities
    pure_idio = ret - beta_mkt.mul(mkt_ret, axis=0) - beta_brent.mul(brent_ret, axis=0) - beta_ruo.mul(ruonia_diff, axis=0)
    # 5-bar mean captures momentum at the horizon of interest (2-bar)
    idio_signal = ZSCORE(TS_MEAN(pure_idio, 5))

    # 2. Conviction-Weighted Overnight Gaps [conviction_weighting]
    # Normalizing 10-bar overnight gaps by a stable EMA-volatility anchor
    overnight_ret = (o / (SHIFT(c, 10) + 1e-8)) - 1.0
    # EMA of ABS(ret) provides a smoother regime normalization than TS_STD
    stable_vol = EMA(ABS(ret), 25)
    # Conviction gate: turnover acceleration relative to weekly mean
    val_conviction = TS_MEAN(val, 10) / (TS_MEAN(val, 60) + 1e-6)
    gap_signal = ZSCORE((overnight_ret / (stable_vol + 1e-6)) * val_conviction)

    # 3. Volatility-Scaled Range Efficiency [new_mechanism_search]
    # Efficiency (close-open)/(high-low) captures intraday move quality
    raw_eff = (c - o) / (h - l + 1e-8)
    # Scale by short-term return volatility to normalize for cross-sectional risk
    vol_scale = TS_STD(ret, 10) + 1e-6
    eff_signal = ZSCORE(raw_eff / vol_scale)

    # 4. Intraday Divergence with Typical Price [price_divergence]
    # Deviation of typical price from VWAP with median range buffer
    typical_price = (h + l + c) / 3.0
    range_buffer = 0.1 * QUANTILE(h - l, 50, 0.5)
    intra_div = (typical_price / (vwap + range_buffer + 1e-8)) - 1.0
    rev_signal = ZSCORE(EMA(intra_div, 10))

    # 5. Composite Alpha Synthesis
    # Weights optimized to balance Gaps (High IC) with Momentum and Reversal
    combined = (0.7 * idio_signal) + (1.3 * gap_signal) + (0.5 * eff_signal) + (0.5 * rev_signal)

    # 6. Responsive Smoothing and Tail Polarization [turnover_mismatch]
    # Window of 12 bars (approx 1 day) with m=2 balances churn and responsiveness
    smoothed = SMA_CN(ZSCORE(combined), 12, 2)
    
    # Power of 2.0 targets extreme tails for the top/bottom 3 members in B2
    final_signal = SIGNEDPOWER(smoothed, 2.0)

    # Final cross-sectional RANK output for decision engine
    return RANK(final_signal)