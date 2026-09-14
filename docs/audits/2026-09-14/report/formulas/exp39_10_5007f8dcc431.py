from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core fields for cross-sectional processing
    # adj_close for returns; raw prices for gaps and intraday structure
    c = panel["adj_close"].unstack("secid")
    raw_c = panel["close"].unstack("secid")
    o = panel["open"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    val = panel["value"].unstack("secid")
    
    # Exogenous context: Market (MOEX), Oil (Brent), and FX (USD/RUB)
    mkt_ret = panel["mkt_ret"].unstack("secid").iloc[:, 0]
    brent_ret = DELTA(LOG(panel["brent"].unstack("secid").iloc[:, 0] + 1e-6), 1)
    usd_ret = DELTA(LOG(panel["usdrub"].unstack("secid").iloc[:, 0] + 1e-6), 1)

    # 1. Multi-Factor Idiosyncratic Momentum
    # Using 30-bar windows to balance macro sensitivity and signal responsiveness
    beta_mkt = SHIFT(REGBETA(ret, mkt_ret, 30), 1)
    beta_brent = SHIFT(REGBETA(ret, brent_ret, 30), 1)
    beta_usd = SHIFT(REGBETA(ret, usd_ret, 30), 1)
    
    # Isolate pure idiosyncratic returns by subtracting market, oil, and FX betas
    idio_ret = ret - beta_mkt.mul(mkt_ret, axis=0) - beta_brent.mul(brent_ret, axis=0) - beta_usd.mul(usd_ret, axis=0)
    
    # Liquidity Conviction: Scale momentum by volume surge relative to local median
    vol_conviction = TS_MEAN(val, 10) / (TS_MEAN(val, 50) + 1e-6)
    idio_signal = ZSCORE(TS_MEAN(idio_ret, 5) * vol_conviction)

    # 2. Smooth Volatility-Normalized Gaps
    # Replacing TS_MAX with TS_STD for smoother rank stability [volatility_scaling_improvement]
    overnight_ret = (o / (SHIFT(raw_c, 10) + 1e-8)) - 1.0
    gap_vol = TS_STD(ret, 20) + 1e-6
    gap_signal = ZSCORE(overnight_ret / gap_vol)

    # 3. Trend-Conditional Liquidity Exhaustion
    # Captures mean-reversion (negative correlation) in low-conviction trends
    trend_strength = RSQUARE_T(c, 20)
    liq_exhaust = -TS_CORR(ret, val, 25) 
    exhaust_signal = ZSCORE(RANK(liq_exhaust) * (1.0 - trend_strength))

    # 4. Intraday Efficiency Interaction
    # Captures price discovery quality interacted with volume shock to identify persistence
    range_eff = (raw_c - o) / (h - l + 1e-8)
    vol_shock = TS_MEAN(val, 10) / (TS_MEAN(val, 60) + 1e-6)
    eff_signal = ZSCORE(RANK(range_eff) * RANK(vol_shock))

    # 5. Composite Alpha Synthesis
    # Balanced weights: prioritizing idio-momentum and gaps, with reversal for diversification
    composite = (
        1.0 * idio_signal + 
        1.1 * gap_signal + 
        0.7 * exhaust_signal + 
        0.4 * eff_signal
    )

    # 6. Responsive Smoothing and Tail Stabilization
    # Increased SMA_CN window (25) and reduced power (1.3) to reduce B2 turnover [turnover_regularization]
    polarized = SIGNEDPOWER(ZSCORE(composite), 1.3)
    final_factor = SMA_CN(polarized, 25, 1)

    # Return final cross-sectional RANK for decision grid
    return RANK(final_factor)