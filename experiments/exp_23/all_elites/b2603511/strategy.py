from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs for cross-sectional processing
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Residual Momentum: Use 60-day window for better recency and responsiveness
    # Shorter window reduces lag and improves RankICIR recency
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)

    # 2. Price Strength: Capture divergence from VWAP
    # Use as a short-term microstructure alpha to complement trend momentum
    price_strength = (close / (vwap + 1e-9)) - 1.0

    # 3. Liquidity Adjustment: Amihud-based penalty
    # Filter by median turnover to suppress signals in regime-volatile low-liquidity zones
    amihud = (ret.abs() / (val + 1e-10)).rolling(60).median()
    liq_penalty = RANK(-amihud)

    # 4. Integrate signals: Combine momentum and microstructure with liquidity filter
    # Equal weighting allows for balanced exposure to both trend and reversal mechanisms
    raw_signal = (momentum + 0.5 * price_strength) * liq_penalty

    # 5. Volatility Scaling and Final Rank
    # Scaling by 20-day volatility normalizes the cross-section to risk-adjusted return
    final_signal = raw_signal / (TS_STD(ret, 20) + 1e-9)

    # 6. Final normalization using RANK to ensure stability for long-only book construction
    return RANK(final_signal)