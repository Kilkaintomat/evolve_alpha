from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core fields for cross-sectional and time-series logic
    # adj_close for returns, vwap for fair value, and value for conviction
    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    o = panel["open"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    val = panel["value"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid").iloc[:, 0] # Series for broadcast
    brent = panel["brent"].unstack("secid").iloc[:, 0] # Series for regression

    # 1. Multi-Factor Idiosyncratic Isolation [residualization_expansion]
    # Using a 60-bar window to capture regime-sensitive beta to both market and oil
    # Shifted beta ensures the factor is strictly causal
    beta_mkt = SHIFT(REGBETA(ret, mkt_ret, 60), 1)
    brent_ret = DELTA(LOG(brent + 1e-6), 1)
    beta_brent = SHIFT(REGBETA(ret, brent_ret, 60), 1)
    
    # Calculate residuals by subtracting market and commodity components
    idio_ret = ret.sub(beta_mkt.mul(mkt_ret, axis=0), axis=0).sub(beta_brent.mul(brent_ret, axis=0), axis=0)
    # 10-bar mean idiosyncratic return captures weekly momentum persistence
    idio_comp = ZSCORE(TS_MEAN(idio_ret, 10))

    # 2. Volume-Driven Liquidity Shock [new_mechanism_search]
    # Interacts abnormal ruble volume with the direction of the return
    # High-volume moves often signal exhaustion or institutional conviction
    rel_vol = val / (TS_MEAN(val, 50) + 1e-6)
    liq_shock = ZSCORE(rel_vol * SIGN(ret))

    # 3. Scale-Invariant Intraday Divergence [price_divergence]
    # Deviation of geometric mean price from VWAP, adjusted for range stability
    # Buffer prevents signal explosion on low-range bars
    range_buffer = 0.05 * TS_MEAN(h - l, 50)
    intra_div = ((h * l) ** 0.5) / (vwap + range_buffer + 1e-8) - 1.0
    # Short EMA to capture fast mean-reversion signals before they decay
    intra_comp = ZSCORE(EMA(intra_div, 15))

    # 4. Volatility-Scaled Overnight Gaps [volatility_scaling]
    # Scaling gaps by their own volatility rather than total return volatility
    overnight_ret = (o / SHIFT(c, 10)) - 1.0
    gap_vol = TS_STD(overnight_ret, 20)
    gap_comp = ZSCORE(overnight_ret / (gap_vol + 1e-6))

    # 5. Composite Signal Synthesis
    # Weights balanced between momentum (idio), reversal (intra), and conviction (liq_shock, gap)
    # Weights favor idiosyncratic and gap components which historically show higher IC t-stats
    combined = (0.8 * idio_comp) + (0.6 * intra_comp) + (1.2 * gap_comp) + (0.5 * liq_shock)

    # 6. Balanced Smoothing for Turnover Control [turnover_regularization]
    # Reduced window from Parent 1's 120 bars to 40 bars (approx 4 trading days)
    # SMA_CN with m=2 provides persistence to keep B2 turnover manageable
    smoothed_signal = SMA_CN(combined, 40, 2)

    # 7. Tail Polarization [non_linear_projection]
    # Applying power transform to prioritize high-conviction tails for B2 tail selection
    # exponent 1.5 is less aggressive than Parent 2's 3.0 to maintain RankIC integrity
    final_signal = SIGNEDPOWER(ZSCORE(smoothed_signal), 1.5)

    # Final cross-sectional rank for execution
    return RANK(final_signal)