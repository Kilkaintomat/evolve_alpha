from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core fields for cross-sectional processing
    # Using adj_close for returns and volume/value for liquidity context
    c = panel["adj_close"].unstack("secid")
    o = panel["open"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    val = panel["value"].unstack("secid")
    
    # Exogenous context: market and oil indices
    mkt_ret = panel["mkt_ret"].unstack("secid").iloc[:, 0]
    brent = panel["brent"].unstack("secid").iloc[:, 0]
    brent_ret = DELTA(LOG(brent + 1e-6), 1)

    # 1. Dynamic Idiosyncratic Momentum [residualization_tuning]
    # Using a 60-bar window (approx 1 week) to capture shifting exposures
    # SHIFT(1) maintains causality for the hourly decision grid
    beta_mkt = SHIFT(REGBETA(ret, mkt_ret, 60), 1)
    beta_oil = SHIFT(REGBETA(ret, brent_ret, 60), 1)
    idio_ret = ret.sub(beta_mkt.mul(mkt_ret, axis=0), axis=0).sub(beta_oil.mul(brent_ret, axis=0), axis=0)
    # Capturing short-term momentum in the residual component
    idio_comp = ZSCORE(TS_MEAN(idio_ret, 8))

    # 2. Rank-Normalized Liquidity Shock [liquidity_interaction]
    # Captures where price moves are backed by relative turnover surges
    # Using TS_RANK cross-sectionally to avoid outlier distortion from Parent 2
    rel_vol = TS_MEAN(val, 10) / (TS_MEAN(val, 60) + 1e-6)
    vol_conviction = RANK(rel_vol)
    # Range efficiency: move quality relative to the bar's spread
    range_eff = (c - o) / (h - l + 1e-8)
    eff_comp = ZSCORE(range_eff * vol_conviction)

    # 3. Volatility-Buffered Intraday Skew [new_mechanism_search]
    # Measuring where VWAP sits relative to the High-Low range with a buffer
    # EMA(15) provides stability across the intraday session
    range_buffer = TS_MEAN(h - l, 60)
    intra_skew = (h + l - 2 * vwap) / (h - l + 0.1 * range_buffer + 1e-8)
    skew_comp = ZSCORE(EMA(intra_skew, 15))

    # 4. Normalized Overnight Gaps [volatility_scaling]
    # Scaling gaps by realized volatility to ensure regime-invariant signals
    overnight_ret = (o / SHIFT(c, 10)) - 1.0
    realized_vol = TS_STD(ret, 20)
    gap_comp = ZSCORE(overnight_ret / (realized_vol + 1e-6))

    # 5. Composite Synthesis & Tail Shaping
    # Combining components with weights leaning toward idiosyncratic momentum and gaps
    composite = (1.0 * idio_comp + 0.7 * eff_comp + 0.6 * skew_comp + 1.2 * gap_comp)
    
    # SIGNEDPOWER(2.0) polarizes the signal for B2 tail selection (top/bottom 3)
    polarized = SIGNEDPOWER(ZSCORE(composite), 2.0)

    # 6. Optimized Smoothing for Churn Control [signal_decay_misalignment]
    # Reduced window to 12 bars to align with the faster information decay of hourly bars
    # m=2 provides the necessary persistence for the B2 rebalancing logic
    final_alpha = SMA_CN(polarized, 12, 2)

    # Final cross-sectional rank for the decision engine
    return RANK(final_alpha)