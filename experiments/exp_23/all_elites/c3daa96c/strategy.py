from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Gap Alpha captures overnight vs intraday information diffusion
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight_ret - intraday_ret)

    # 2. Residual Momentum: Beta-neutralized trend intensity with 40-bar decay
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 40)

    # 3. Soft Liquidity Gate: Amihud-based filter using a softer sigmoid to reduce binary turnover
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(4.0 * (amihud_rel - 1.0))) # Reduced intensity from 8.0 to 4.0

    # 4. Regime Adjustment: Parkinson-based volatility damping without hard clipping
    # Using a soft sigmoid (logistic) instead of clip(0, None) to maintain signal for low-vol assets
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 40)
    regime_gate = 1.0 / (1.0 + np.exp(ZSCORE(vol_proxy) - 1.0)) # Softened regime damping

    # 5. Combined Alpha Construction: Weighted momentum, microstructure, and gating
    raw_signal = (RANK(momentum) * liq_gate) + (0.5 * gap_alpha)

    # 6. Final adaptive smoothing: Increased EMA window from 12 to 20 to lower annual turnover
    # This balances response time with the turnover constraints observed in the parent
    return RANK(EMA(raw_signal * regime_gate, 20))