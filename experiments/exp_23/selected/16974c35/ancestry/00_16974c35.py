from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD, EMA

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

    # 1. Residual Momentum with long-term decay for structural persistence
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 252)

    # 2. Mean-reverting Microstructure: VWAP divergence to capture institutional drift
    vwap_div = (close / (vwap + 1e-6) - 1.0)

    # 3. Overnight Gap: Structural alpha from overnight information diffusion
    gap = (open_p / close.shift(1) - 1.0)

    # 4. Liquidity-Risk Penalty: Amihud proxy penalizes illiquid, high-impact trades
    amihud = (resid_ret.abs() / (val + 1e-6)).rolling(60).median()
    liq_penalty = RANK(-amihud)

    # 5. Volatility Regime: Parkinson range ratio captures intraday regime risk
    parkinson = np.log(np.maximum(high / (low + 1e-6), 1.0001))**2
    vol_regime = EMA(parkinson, 60) / (EMA(parkinson, 252) + 1e-6)

    # 6. Composite Alpha: Blend momentum, mean reversion, and gaps with risk-adjustment
    # Using longer decay (90) to reduce signal churn compared to the original 20-day window
    raw_signal = (momentum + 0.3 * gap - 0.2 * vwap_div) * liq_penalty
    smoothed_signal = DECAYLINEAR(raw_signal, 90) / (vol_regime + 0.5)

    # 7. Final cross-sectional normalization for stable long-only book weights
    return ZSCORE(smoothed_signal)