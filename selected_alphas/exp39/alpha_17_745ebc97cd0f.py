from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core fields to maintain cross-sectional alignment
    c = panel["close"].unstack("secid")
    o = panel["open"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    v = panel["volume"].unstack("secid")
    val = panel["value"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    
    # 1. Responsive Idiosyncratic Residualization
    # Using a 30-bar window (3 trading days) to capture faster hourly regime shifts
    # SHIFT(1) is critical to prevent lookahead bias in the beta estimate
    beta = SHIFT(REGBETA(ret, mkt_ret, 30), 1)
    idio_ret = ret.sub(beta.mul(mkt_ret, axis=0), axis=0)
    
    # 2. Robust Stochastic Oscillator with Volatility Floor
    # Window 20 (2 trading days) for idiosyncratic range capture
    # [volatility_bias] insight: add floor to prevent division by zero or near-zero
    w_stoch = 20
    low_min = TS_MIN(l, w_stoch)
    high_max = TS_MAX(h, w_stoch)
    vol_floor = TS_MEAN(h - l, 500)
    raw_osc = (c - low_min) / (high_max - low_min + 0.1 * vol_floor + 1e-8)
    
    # 3. Liquidity Conviction weighting
    # Ratio of short-term (5-bar) to medium-term (50-bar) volume to identify shocks
    v_conviction = TS_MEAN(v, 5) / (TS_MEAN(v, 50) + 1e-8)
    
    # 4. Overnight Gap Reversal
    # Capturing overnight moves normalized by trailing volatility
    # Using 10-bar shift for the MOEX daily cycle
    overnight_ret = (o / SHIFT(c, 10)) - 1.0
    vol_2d = TS_STD(ret, 20)
    gap_signal = ZSCORE(overnight_ret / (vol_2d + 1e-8))
    
    # 5. Composite Signal Synthesis
    # Combine price-range reversal, idiosyncratic momentum, and overnight gaps
    # Using LOG(1+v_conviction) to dampen extreme volume outliers
    combined = (raw_osc * LOG(1 + v_conviction)) + (0.5 * ZSCORE(TS_MEAN(idio_ret, 5))) + (0.3 * gap_signal)
    
    # 6. Tail Polarization and Responsive Smoothing
    # Polarization (power 2.0) highlights the top/bottom candidates for B2 selection
    # SMA_CN(15, 2) reduces lag compared to Parent 2 while maintaining low turnover
    polarized = SIGNEDPOWER(ZSCORE(combined), 2.0)
    smooth_alpha = SMA_CN(polarized, 15, 2)
    
    # 7. Final Normalization
    # Return RANK to ensure stable membership in the B2 tail-selection engine
    return RANK(smooth_alpha)