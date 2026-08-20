from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, RANK, EMA, DECAYLINEAR, ZSCORE, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')  # Exogenous context for regime filtering

    # 1. Idiosyncratic Alpha: Beta-neutral residual return
    # Use 252-day regression to strip market beta; standard methodology for idiosyncratic signal
    beta = REGBETA(ret, mkt_ret, 252)
    residual_ret = ret - beta.shift(1) * mkt_ret
    momentum = residual_ret.rolling(20).mean()

    # 2. Macro-Regime Conditioning: Use USDRUB trend to modulate momentum sign
    # If the FX trend is positive, we flip/gate the momentum signal to match regime behavior
    fx_trend = (usdrub / usdrub.shift(20)) - 1
    momentum_gated = momentum * np.sign(fx_trend + 1e-9)

    # 3. Microstructure: Overnight Gap Return
    # Captures price action during non-trading hours, distinct from daily trends
    overnight_gap = (open_p / close.shift(1)) - 1

    # 4. Liquidity-weighted conviction
    # Scale alpha by relative turnover to ensure high-conviction signals dominate
    avg_vol = volume.rolling(60).mean()
    rel_vol = volume / (avg_vol + 1e-9)

    # 5. Combined Alpha Mechanism
    # Integrate gated momentum with overnight dynamics, weighted by relative liquidity
    raw_signal = (momentum_gated + 0.5 * overnight_gap) * rel_vol

    # 6. Stability and Turnover Control
    # Apply heavy decay-based smoothing to enforce low churn, targeting the turnover penalty
    smoothed = DECAYLINEAR(raw_signal, 20)

    # 7. Final cross-sectional normalization
    # RANK ensures the distribution is robust against outliers and consistent for book building
    return RANK(smoothed)