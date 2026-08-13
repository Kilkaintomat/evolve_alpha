from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Decomposition of overnight vs intraday alpha for microstructure signal
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = overnight_ret - intraday_ret

    # 2. Dynamic microstructure cost estimation using spread relative to turnover
    # Scaling the spread proxy by volume isolates genuine transaction cost frictions
    spread = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    spread_proxy = RANK(spread) / (RANK(turnover) + 1e-6)

    # 3. Liquidity-Beta Interaction: Replacing crowded momentum with idiosyncratic sensitivity
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    liq_beta = REGBETA(resid_ret, turnover, 60)
    signal_beta = resid_ret * liq_beta

    # 4. Dynamic Liquidity Gate: Sigmoid transform with adaptive thresholds
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    # Threshold shifts dynamically based on trailing 252-day market liquidity regimes
    threshold = amihud_rel.rolling(252).quantile(0.5)
    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - threshold)))

    # 5. Signal construction balancing liquidity gating, microstructure friction, and gap alpha
    raw_signal = (RANK(signal_beta) * liq_gate) - 0.25 * RANK(spread_proxy) + 0.15 * RANK(gap_alpha)

    # 6. Parkinson Regime adjustment for volatility-aware scaling
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    regime_gate = 1.0 / (1.0 + RANK(vol_proxy))

    # 7. Smoothing and return cross-sectional rank for stable portfolio decisions
    # Increased responsiveness by tightening smoothing windows for lower turnover
    return RANK(EMA(raw_signal * regime_gate, 3))