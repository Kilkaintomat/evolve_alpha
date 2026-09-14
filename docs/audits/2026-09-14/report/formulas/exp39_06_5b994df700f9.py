from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core fields for cross-sectional and time-series analysis
    # Using adj_close for returns and ruble value for conviction filtering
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
    # Use a reactive 30-bar beta for residualization to capture hourly regime shifts
    # SHIFT(1) ensures the residual is causal
    beta_mkt = SHIFT(REGBETA(ret, mkt_ret, 30), 1)
    idio_ret = ret.sub(beta_mkt.mul(mkt_ret.iloc[:, 0], axis=0), axis=0)
    
    # Decouple idiosyncratic returns from Brent oil moves using log returns for scale independence
    brent_ret = DELTA(LOG(brent + 1e-6), 1)
    beta_brent = SHIFT(REGBETA(idio_ret, brent_ret.iloc[:, 0], 30), 1)
    pure_idio_ret = idio_ret.sub(beta_brent.mul(brent_ret.iloc[:, 0], axis=0), axis=0)
    
    # Capture 1-day momentum of the purified residual
    idio_signal = ZSCORE(TS_MEAN(pure_idio_ret, 10))

    # 2. Liquidity Shock Conviction (Insight [new_mechanism_search])
    # Interacting relative ruble turnover with return sign to isolate high-conviction moves
    # Rel_val captures shocks; SIGN(ret) provides the direction
    rel_val = val / (TS_MEAN(val, 50) + 1e-6)
    liq_shock = ZSCORE(rel_val * SIGN(pure_idio_ret))

    # 3. Stabilized Intraday Skew Reversal
    # Normalizing VWAP position relative to high-low range with a volatility buffer
    # Buffer prevents signal explosion during low-volume hours
    range_buffer = 0.1 * TS_MEAN(h - l, 50)
    intra_skew = (h + l - 2 * vwap) / (h - l + range_buffer + 1e-8)
    skew_signal = ZSCORE(EMA(intra_skew, 10))

    # 4. Volatility-Consistent Overnight Gaps (Insight [volatility_scaling])
    # Scaling gaps by trailing gap-specific volatility to improve rank consistency
    overnight_ret = (o / SHIFT(c, 10)) - 1.0
    gap_vol = TS_STD(overnight_ret, 20)
    val_conviction = TS_MEAN(val, 10) / (TS_MEAN(val, 50) + 1e-6)
    gap_signal = ZSCORE((overnight_ret / (gap_vol + 1e-6)) * val_conviction)

    # 5. Composite Alpha Synthesis
    # Integrating four independent mechanisms; weights balanced for contribution
    # liq_shock added to capture high-conviction events often missed by simple momentum
    combined = (0.5 * idio_signal) + (0.7 * liq_shock) + (0.8 * skew_signal) + (1.2 * gap_signal)

    # 6. Tail Polarization before Smoothing (Insight [non_linear_projection])
    # Apply power to Z-scored composite to emphasize tail signals for B2 membership
    polarized = SIGNEDPOWER(ZSCORE(combined), 2.0)

    # 7. Turnover-Aware Smoothing (Insight [turnover_regularization])
    # Increased window to 40 bars with m=2 persistence to mitigate the 0.0025*turnover penalty
    # This addresses the high turnover (521.7) seen in the parent
    refined_alpha = SMA_CN(polarized, 40, 2)

    # Final cross-sectional ranking for the B2 decision engine
    return RANK(refined_alpha)