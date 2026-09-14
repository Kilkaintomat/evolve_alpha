from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data for wide-format operations
    # We use adj_close for returns and raw close/vwap for levels to ensure consistency
    c = panel["close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    val = panel["value"].unstack("secid")
    vol = panel["volume"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    lo = panel["low"].unstack("secid")
    h = panel["high"].unstack("secid")

    # 1. Idiosyncratic Return Isolation (Addressing [regresi_window_tuning])
    # Reduced window to 120 bars (~12 trading days) to capture more dynamic local beta
    resid_ret = REGRESI(ret, mkt_ret, 120)

    # 2. Liquidity-Weighted Price Anchor (From Parent 2)
    # Measures if the current vwap is trading above/below its liquidity-fair price
    # win=20 captures immediate liquidity context (~2 days)
    smooth_val = EMA(val, 20)
    smooth_vol = EMA(vol, 20)
    price_anchor = smooth_val / (smooth_vol + 1e-9)
    price_dev = vwap - price_anchor

    # 3. Idiosyncratic Velocity (From Parent 1)
    # Captures momentum of the market-neutral component
    idio_velocity = DELTA(EMA(resid_ret, 10), 10)

    # 4. Stochastic Range Position (RSV)
    # Using 120-bar window (~12 days) for medium-term structural context
    win_slow = 120
    rsv = (c - TS_MIN(lo, win_slow)) / (TS_MAX(h, win_slow) - TS_MIN(lo, win_slow) + 1e-12)

    # 5. Volume Conviction Mechanism (Addressing [strategy_mutation])
    # Uses correlation of price and volume to confirm the strength of the move
    # SIGNEDPOWER(x, 1.5) dampens extreme correlations while preserving sign
    conviction = SIGNEDPOWER(CORR(vwap, vol, 20), 1.5)

    # 6. Composite Signal Synthesis
    # We combine relative value (price_dev), momentum (velocity), and cycle (rsv)
    # Multiplication by (1.0 + conviction) gates the signal by liquidity confirmation
    # Subtracting the ZSCORE of the residual return helps capture mean-reversion in residuals
    state_signal = ZSCORE(price_dev) + ZSCORE(rsv) + ZSCORE(idio_velocity)
    raw_signal = state_signal * (1.0 + conviction) - ZSCORE(EMA(resid_ret, 20))

    # 7. Volatility Normalization (Beneficial Pattern from Parents)
    # Scale by trailing volatility to stabilize Sharpe/Sortino ratios
    # Offset by 1.0 to ensure the denominator is stable
    vol_scaling = TS_STD(resid_ret, 60) + 1.0
    norm_signal = raw_signal / vol_scaling

    # 8. Final Smoothing and Output (Addressing [autocorrelation_bottleneck])
    # DECAYLINEAR(10) provides a balance between noise reduction and responsiveness
    # It is less laggy than a long EMA and helps with the high autocorrelation issue
    final_rank = RANK(norm_signal)
    return DECAYLINEAR(final_rank, 10)