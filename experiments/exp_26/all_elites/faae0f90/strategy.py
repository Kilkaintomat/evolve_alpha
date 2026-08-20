from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, EMA, ZSCORE, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data for vectorized cross-sectional operations
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Residual return beta-neutralization
    beta = REGBETA(ret, mkt_ret, 252)
    residual_ret = ret - beta.shift(1) * mkt_ret

    # 2. Intraday price pressure: Reversal component
    price_pressure = (close / (vwap + 1e-9)) - 1.0

    # 3. Macro-regime gating using USDRUB trend (1-month)
    macro_diff = (usdrub / usdrub.shift(20) - 1.0)
    regime_gate = 1.0 / (1.0 + np.exp(-10.0 * macro_diff))

    # 4. Lead-Lag mechanism: Cross-sectional interaction with lagged market returns
    # This captures the sensitivity of the asset to market-wide information asymmetry
    lead_lag = residual_ret * mkt_ret.shift(1)

    # 5. Liquidity-adjusted volume conviction
    # Using rolling correlation of return and volume as a signal of price-flow conviction
    conviction = CORR(residual_ret, volume, 60)

    # 6. Hybrid Alpha Signal
    # Combining reversal, lead-lag, and conviction, scaled by regime filters
    raw_signal = (ZSCORE(price_pressure) + ZSCORE(lead_lag)) * conviction * regime_gate

    # 7. Aggressive EMA smoothing to reduce churn and enforce persistence
    # Increasing window to 60 to align with decay horizon and reduce turnover reg penalty
    smoothed_signal = EMA(raw_signal, 60)

    return ZSCORE(smoothed_signal)