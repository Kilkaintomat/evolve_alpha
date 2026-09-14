from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Wide-Format Extraction
    # begin x secid alignment for cross-sectional operations
    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    vol = panel["volume"].unstack("secid")
    val = panel["value"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    imoex = panel["imoex"].unstack("secid")
    turnover = panel["turnover"].unstack("secid")

    # 2. Multi-Scale Idiosyncratic Isolation [window_tuning]
    # 60 bars (6 days) captures local beta shifts better than the 120-bar parent
    beta_fast = REGBETA(ret, mkt_ret, 60)
    resid = ret - SHIFT(beta_fast, 1) * mkt_ret

    # 3. Component A: Liquidity-Weighted Price Deviation [scale_optimization]
    # Using ZSCORE of the log-ratio to provide a unitless measure of value
    # win=30 captures the 3-day ruble-volume concentration center
    price_anchor = EMA(val, 30) / (EMA(vol, 30) + 1e-12)
    val_spread = ZSCORE(LOG(price_anchor / (c + 1e-12)))

    # 4. Component B: Market-Relative Impulse [new_mechanism_search]
    # Captures stocks that are trending while the market is flat or vice versa
    # Using 20-bar correlation to identify decoupling events
    mkt_decouple = 1.0 - ABS(CORR(ret, mkt_ret, 20))
    mkt_rel_impulse = ZSCORE(LOG(c / (SHIFT(imoex, 1) + 1e-12))) * mkt_decouple

    # 5. Component C: Idiosyncratic State & Velocity
    # Combining stochastic position (20-bar) with idiosyncratic momentum (10-bar)
    velocity = ZSCORE(SLOPE_T(resid, 10))
    rsv = (c - TS_MIN(lo, 20)) / (TS_MAX(h, 20) - TS_MIN(lo, 20) + 1e-12)
    state_signal = ZSCORE(rsv - 0.5) + velocity

    # 6. Tail-Risk Mitigation [robustness]
    # Penalize negative skewness (40 bars) and high volume-volatility shocks
    skew_penalty = RANK(TS_SKEW(ret, 40))
    vol_shock = RANK(TS_STD(ret, 10) / (TS_STD(ret, 60) + 1e-6))

    # 7. Signal Synthesis with Non-Linear Amplification
    # Synthesis of Value + Market-Relative + Idiosyncratic Momentum
    # SIGNEDPOWER(1.1) amplifies the strongest signals without extreme turnover
    raw_combined = val_spread + mkt_rel_impulse + state_signal
    amplified = SIGNEDPOWER(ZSCORE(raw_combined), 1.1)

    # 8. Conviction & Volatility Gating [volatility_normalization]
    # Uses 30-bar price-volume correlation to reward liquid participation
    # Normalizes by 60-bar idiosyncratic volatility for risk-parity weights
    conviction = 1.0 + RANK(CORR(c, turnover, 30))
    vol_norm = TS_STD(resid, 60) + 1e-6
    gated_signal = (amplified * conviction) / vol_norm

    # 9. Final Defensive Filter
    # Subtract tail penalties before the final cross-sectional rank
    final_raw = ZSCORE(gated_signal) - (0.5 * skew_penalty + 0.5 * vol_shock)

    # 10. Output Smoothing [autocorrelation_bottleneck]
    # DECAYLINEAR(4) balances the high turnover of Parent 2 and staleness of Parent 1
    return DECAYLINEAR(RANK(final_raw), 4)