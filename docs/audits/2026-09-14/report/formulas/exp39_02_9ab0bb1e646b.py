from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core fields for cross-sectional processing
    # Using adj_close for returns; open/close/high/low for intraday mechanics
    c = panel["adj_close"].unstack("secid")
    raw_c = panel["close"].unstack("secid")
    o = panel["open"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    val = panel["value"].unstack("secid")
    # Exogenous market and commodity returns
    mkt_ret = panel["mkt_ret"].unstack("secid").iloc[:, 0]
    brent = panel["brent"].unstack("secid").iloc[:, 0]

    # 1. Dynamic Idiosyncratic Isolation [residualization_expansion]
    # Shortened window (60 bars ~ 1 week) to capture faster regime shifts in oil/market sensitivity
    # mandatory SHIFT(1) to ensure no look-ahead
    brent_ret = DELTA(LOG(brent + 1e-6), 1)
    beta_mkt = SHIFT(REGBETA(ret, mkt_ret, 60), 1)
    beta_brent = SHIFT(REGBETA(ret, brent_ret, 60), 1)
    
    # Remove market and commodity beta to isolate idiosyncratic momentum
    idio_ret = ret.sub(beta_mkt.mul(mkt_ret, axis=0), axis=0).sub(beta_brent.mul(brent_ret, axis=0), axis=0)
    # 5-bar mean captures the immediate persistence of specific returns
    idio_comp = ZSCORE(TS_MEAN(idio_ret, 5))

    # 2. Skew-Adjusted Range Efficiency [new_mechanism_search]
    # Range Efficiency captures move quality relative to the bar's volatility
    range_eff = (raw_c - o) / (h - l + 1e-8)
    # TS_SKEW identifies asymmetric distribution shifts over the last two trading days
    ret_skew = TS_SKEW(ret, 20)
    # Volume shock (10-bar vs 60-bar) normalized cross-sectionally [liquidity_interaction]
    rel_vol_z = ZSCORE(TS_MEAN(val, 10) / (TS_MEAN(val, 60) + 1e-6))
    eff_comp = ZSCORE(range_eff * rel_vol_z - 0.5 * ret_skew)

    # 3. Scale-Invariant Intraday Divergence [price_divergence]
    # Deviation of geometric mean price from VWAP with a range-based buffer
    range_buffer = QUANTILE(h - l, 40, 0.5)
    intra_div = ((h * l) ** 0.5) / (vwap + range_buffer + 1e-8) - 1.0
    intra_comp = ZSCORE(EMA(intra_div, 15))

    # 4. Volatility-Normalized Overnight Gaps [volatility_scaling]
    # Scaling gaps by a faster rolling standard deviation (20 bars) to handle clusters
    overnight_ret = (o / SHIFT(raw_c, 10)) - 1.0
    recent_vol = TS_STD(ret, 20)
    gap_comp = ZSCORE(overnight_ret / (recent_vol + 1e-6))

    # 5. Composite Alpha Synthesis
    # Re-weighted to balance idiosyncratic momentum and overnight structural gaps
    # Applying final ZSCORE to the composite to ensure balanced distribution before polarization
    composite = ZSCORE(
        1.0 * idio_comp +
        0.5 * eff_comp +
        0.4 * intra_comp +
        1.2 * gap_comp
    )

    # 6. Tail Polarization and Persistence Filtering [turnover_regularization]
    # SIGNEDPOWER(1.8) concentrates signal on tail members for B2 (top/bottom 3)
    # SMA_CN window of 25 bars (m=1) balances responsiveness with membership stability
    polarized = SIGNEDPOWER(composite, 1.8)
    refined_alpha = SMA_CN(polarized, 25, 1)

    # Return final cross-sectional rank
    return RANK(refined_alpha)