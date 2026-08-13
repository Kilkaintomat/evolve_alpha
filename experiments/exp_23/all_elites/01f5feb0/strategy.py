from __future__ import annotations
import numpy as np
import pandas as pd
from helper import DECAYLINEAR, ZSCORE, REGBETA, EMA, RANK, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for efficient processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Microstructure: Normalized VWAP divergence using 60-day median
    # Captured as price deviation, damped by relative volume to mitigate liquidity noise
    vol_med = val.rolling(60).median()
    vwap_div = ((close / (vwap + 1e-6)) - 1.0) * np.log1p(val / (vol_med + 1e-6))

    # 2. Residual Momentum: Isolate idiosyncratic component from market beta
    # Longer 252-bar decay window to capture persistent trends and reduce churn
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 252)

    # 3. Reversal: Extended 60-day mean reversion to avoid short-term noise
    # Longer lookback captures stable anomalies less susceptible to execution slippage
    reversal = -1.0 * ret.rolling(60).mean()

    # 4. Volatility Scaling: Use 252-bar standard deviation to dampen across regimes
    # Provides a more stable scaling factor than Parkinson range during low-volume periods
    vol_scale = TS_STD(ret, 252) + 1e-6

    # 5. Liquidity Proxy: Amihud-based measure to filter for stable/liquid names
    # Reduces style correlation with pure price-based momentum
    amihud = ret.abs() / (val + 1e-6)
    liq_adj = RANK(-DECAYLINEAR(amihud, 252))

    # 6. Signal Construction: Blend of trend, reversal, and microstructure pressure
    # Weights adjusted to favor persistent components (momentum) while keeping reversal/vwap for noise-filtering
    raw_signal = (0.6 * momentum + 0.2 * reversal - 0.2 * vwap_div) / vol_scale
    final_signal = raw_signal * liq_adj

    # 7. Normalization: Final ZSCORE for robust ranking across names
    return ZSCORE(final_signal)