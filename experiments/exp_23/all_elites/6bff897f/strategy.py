from __future__ import annotations
import numpy as np
import pandas as pd
from helper import DECAYLINEAR, ZSCORE, REGBETA, EMA, TS_MEAN, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional analysis
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Macro Regime Filter: Identify if the macro trend is stable
    # Using a 60-bar trend in Brent to modulate exposure to market volatility
    macro_trend = (brent / brent.shift(60)) - 1.0
    regime_filter = (macro_trend.rolling(60).std() < 0.05).fillna(True)

    # 2. Microstructure: Normalized VWAP divergence
    # Using ZSCORE to ensure this component doesn't overwhelm the ensemble
    vwap_divergence = ZSCORE((close / (vwap + 1e-6)) - 1.0)

    # 3. Idiosyncratic Momentum: Beta-residualized return
    # 60-day beta estimation provides stability against market noise
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = ZSCORE(DECAYLINEAR(resid_ret, 60))

    # 4. Liquidity Quality: Amihud-style proxy (inverse illiquidity)
    # Filters out names that are noisy or difficult to trade, improving signal quality
    illiquidity = TS_MEAN(np.abs(ret) / (val + 1e-6), 60)
    liquidity_weight = ZSCORE(1.0 / (illiquidity + 1e-6))

    # 5. Ensemble Signal: Combine factors and apply regime modulation
    # EMA smoothing reduces churn; regime filter limits exposure during macro stress
    raw_signal = EMA(momentum - (0.5 * vwap_divergence) + (0.3 * liquidity_weight), 40)
    final_signal = raw_signal * regime_filter

    # 6. Cross-sectional ranking for tail consistency
    return RANK(final_signal)