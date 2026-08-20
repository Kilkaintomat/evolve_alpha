from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for cross-sectional processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure: Improved liquidity-price divergence
    # Capture price pressure by comparing close to vwap, scaled by turnover.
    dev = (c - vwap) / (vwap + 1e-9)
    liquidity_dev = dev * turnover

    # 2. Risk Management: Reactive Parkinson Volatility
    # Measure intraday range to identify high-risk names for dampening.
    parkinson = (np.log(h / l.replace(0, 1e-9)) ** 2) / (4.0 * np.log(2.0))
    # Use 20d EMA instead of 40d to improve reactivity to volatility shocks.
    vol_dampener = EMA(parkinson, 20)

    # 3. Mechanism Expansion: Relative Spread Proxy
    # Amihud-lite component to capture idiosyncratic liquidity risk.
    spread_proxy = (h - l) / (c + 1e-9)
    liq_risk = RANK(spread_proxy)

    # 4. Composite Signal Construction
    # Mean-reversion edge penalized by volatility and liquidity risk factors.
    raw_signal = -1.0 * liquidity_dev / (vol_dampener + 1e-9) - 0.5 * liq_risk

    # 5. Turnover Reduction: Apply DECAYLINEAR to smooth signal decay
    # 10-bar window provides stabilization without excessive lag, reducing the regularizer penalty.
    smoothed_signal = DECAYLINEAR(raw_signal, 10)

    # 6. Final Ranking
    # Monotonic transformation ensures stability for the long-only book.
    return RANK(smoothed_signal)