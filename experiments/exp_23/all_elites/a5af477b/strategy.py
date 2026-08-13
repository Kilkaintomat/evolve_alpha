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

    # 1. Overnight and Intraday Gap decomposition
    # Captured as mean-reverting alpha component
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = overnight_ret - intraday_ret

    # 2. Turnover-relative microstructure cost proxy
    # Replaces generic EMA with volume-scaled spread proxy to capture friction relative to liquidity
    range_val = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    spread_proxy = range_val / (val.rolling(20).mean() + 1e-9)

    # 3. Residual Momentum: Use 60-day window for reactivity
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)

    # 4. Dynamic Amihud Liquidity Gate with adaptive 252-day thresholding
    # Normalizes liquidity filter to historical norm to handle changing market regimes
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    threshold = amihud_rel.rolling(252).quantile(0.5)
    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - threshold)))

    # 5. Combined Signal with non-linear gap alpha weighting
    # Using square root on gap alpha to dampen noise while retaining mean-reversion strength
    raw_signal = (RANK(momentum) * liq_gate) - 0.15 * RANK(spread_proxy) + 0.3 * RANK(np.sign(gap_alpha) * np.sqrt(gap_alpha.abs()))

    # 6. Parkinson Regime adjustment for volatility-aware scaling
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))

    # 7. Final smoothing and cross-sectional normalization
    # EMA window 3 increases responsiveness to reduce lag inherent in earlier 5-day windows
    return RANK(EMA(raw_signal * regime_gate, 3))