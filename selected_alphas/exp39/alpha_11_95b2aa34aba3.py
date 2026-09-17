from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core fields for cross-sectional and time-series analysis
    # Using adj_close for returns and ruble value (turnover) for conviction weighting
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    c = panel["close"].unstack("secid")
    o = panel["open"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    val = panel["value"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    brent = panel["brent"].unstack("secid")

    # 1. Multi-Factor Idiosyncratic Isolation
    # Residualizing against both market and Brent to isolate pure idiosyncratic moves
    # Using a 40-bar window for stable beta estimation (Insight [residualization_expansion])
    beta_mkt = SHIFT(REGBETA(ret, mkt_ret, 40), 1)
    beta_brent = SHIFT(REGBETA(ret, DELTA(LOG(brent), 1), 40), 1)
    idio_ret = ret - beta_mkt.mul(mkt_ret, axis=0) - beta_brent.mul(DELTA(LOG(brent), 1), axis=0)
    # Capturing 1-day idiosyncratic momentum
    idio_signal = ZSCORE(TS_MEAN(idio_ret, 10))

    # 2. Liquidity-Shock Reversal Mechanism
    # Interacting high-volume surges with price direction to find exhaustion points
    # Insight [new_mechanism_search]: ZSCORE of volume ratio * SIGN of return
    vol_ratio = val / (TS_MEAN(val, 60) + 1e-6)
    liq_shock = ZSCORE(vol_ratio) * SIGN(ret)
    shock_signal = ZSCORE(EMA(liq_shock, 15))

    # 3. Conviction-Weighted Overnight Gaps
    # Normalizing gaps by trailing volatility and current turnover conviction
    overnight_ret = (o / SHIFT(c, 10)) - 1.0
    vol_2d = TS_STD(ret, 20)
    # Using a slightly longer 20-bar mean for value conviction to avoid hourly noise
    val_conviction = TS_MEAN(val, 20) / (TS_MEAN(val, 60) + 1e-6)
    gap_signal = ZSCORE((overnight_ret / (vol_2d + 1e-6)) * val_conviction)

    # 4. Composite Alpha Synthesis
    # Combining idiosyncratic momentum, liquidity shocks (reversal), and gaps
    # Weights reflect the high predictive power of gaps and the stabilization from residuals
    combined = (0.6 * idio_signal) - (0.5 * shock_signal) + (1.2 * gap_signal)

    # 5. Stability-Focused Smoothing and Tail Polarization
    # Using a 45-bar window to address [turnover_regularization] and improve fitness
    # SIGNEDPOWER(2.0) highlights tails for B2 without causing excessive churn
    smoothed_alpha = SMA_CN(combined, 45, 2)
    polarized_alpha = SIGNEDPOWER(ZSCORE(smoothed_alpha), 2.0)

    # Final cross-sectional ranking for the B2 decision engine
    return RANK(polarized_alpha)