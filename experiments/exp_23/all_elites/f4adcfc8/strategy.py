from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Overnight and Intraday Gap decomposition for mean-reversion
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = overnight_ret - intraday_ret

    # 2. Turnover-relative microstructure cost
    # Normalize spread by market-wide turnover to capture relative cost frictions
    spread = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    spread_proxy = spread / (val.rolling(60).median() + 1e-9)

    # 3. Residual Momentum: 60-day window for reactivity
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)

    # 4. Dynamic Amihud Liquidity Gate with percentile thresholding
    # Use 252-day trailing distribution to adapt to current liquidity regimes
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    # Percentile-based thresholding for adaptive filtering
    liq_threshold = amihud_rel.rolling(252).quantile(0.5)
    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel / (liq_threshold + 1e-9) - 1.0)))

    # 5. Combined Signal with non-linear gap component
    # Added non-linear boost to gaps to improve mean-reversion capture
    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.3 * RANK(gap_alpha).pow(3)

    # 6. Parkinson Regime adjustment for volatility-aware scaling
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    regime_gate = 1.0 / (1.0 + ZSCORE(parkinson.rolling(60).mean()).clip(0, None))

    # 7. Final smoothing (window 3) and cross-sectional normalization
    # Reduced smoothing to increase reactivity to rapid regime shifts
    return RANK(EMA(raw_signal * regime_gate, 3))