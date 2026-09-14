from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Fundamental Data Unstacking
    # Using adj_close for returns and raw prices for volume-weighted indicators
    c = panel["adj_close"].unstack("secid")
    raw_c = panel["close"].unstack("secid")
    o = panel["open"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    val = panel["value"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    
    # Macro context: Market and Brent Crude (oil sensitivity is high for MOEX)
    mkt_ret = panel["mkt_ret"].unstack("secid").iloc[:, 0]
    brent_ret = DELTA(LOG(panel["brent"].unstack("secid").iloc[:, 0] + 1e-6), 1)

    # 2. Volume-Enhanced Idiosyncratic Momentum [mechanism_expansion]
    # Extracting returns not explained by market or oil moves
    beta_mkt = SHIFT(REGBETA(ret, mkt_ret, 40), 1) # 40-bar for stable macro-sensitivity
    beta_oil = SHIFT(REGBETA(ret, brent_ret, 40), 1)
    pure_idio = ret.sub(beta_mkt.mul(mkt_ret, axis=0), axis=0).sub(beta_oil.mul(brent_ret, axis=0), axis=0)
    
    # Weight momentum by relative turnover intensity to confirm institutional participation
    val_shock = TS_MEAN(val, 10) / (TS_MEAN(val, 60) + 1e-6)
    idio_signal = ZSCORE(TS_MEAN(pure_idio, 8) * val_shock)

    # 3. Conviction-Weighted Overnight Gaps [volatility_scaling]
    # Scaling 10-bar gaps by smoothed volatility and volume intensity
    overnight_ret = (o / (SHIFT(raw_c, 10) + 1e-8)) - 1.0
    stable_vol = EMA(ABS(ret), 50) # Robust normalization against noise
    gap_signal = ZSCORE((overnight_ret / (stable_vol + 1e-6)) * val_shock)

    # 4. Trend-Conditional Liquidity Exhaustion [reversal_logic]
    # Replaces noisy lag-1 reversal with volume-correlated mean reversion
    trend_strength = RSQUARE_T(c, 20)
    liq_exhaust = -TS_CORR(ret, val, 25) # Reversion when volume and return diverge
    exhaust_comp = ZSCORE(liq_exhaust * (1.0 - trend_strength))

    # 5. Intraday Range-Scale Invariant Divergence
    # Captures price deviation from VWAP, normalized by trailing range
    range_buffer = QUANTILE(h - l, 60, 0.5)
    intra_div = ((h + l) / 2.0) / (vwap + 0.1 * range_buffer + 1e-8) - 1.0
    div_signal = ZSCORE(EMA(SIGN(intra_div) * LOG(1.0 + ABS(intra_div)), 15))

    # 6. Composite Alpha Synthesis
    # Weights favor high-conviction gaps and volume-confirmed idiosyncratic moves
    combined = (0.8 * idio_signal) + (1.2 * gap_signal) + (0.6 * exhaust_comp) + (0.4 * div_signal)

    # 7. Tail Polarization and Responsive Smoothing [turnover_optimization]
    # Reduced window to 20 for faster decay; power 2.5 to focus on extreme B2 tails
    smoothed = SMA_CN(ZSCORE(combined), 20, 1)
    final_factor = SIGNEDPOWER(smoothed, 2.5)

    # Final cross-sectional ranking
    return RANK(final_factor)