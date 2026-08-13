from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, REGBETA, EMA, TS_STD, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data components for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: VWAP-close divergence as liquidity pressure proxy
    vwap_divergence = (close / (vwap + 1e-6)) - 1.0

    # 2. Parkinson volatility: Intraday dispersion, smoothed to 126 days to reduce noise
    parkinson = (np.log(np.maximum(high / low, 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 126)

    # 3. Residual Momentum: Idiosyncratic skill; reduced window to 90 days for better responsiveness
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 90)

    # 4. Macro-regime filter: Reduce signal strength during periods of high USDRUB volatility
    macro_vol = TS_STD(usdrub, 30)
    regime_filter = 1.0 / (1.0 + macro_vol / (macro_vol.rolling(252).mean() + 1e-9))

    # 5. Liquidity Filter: Relaxed threshold to 0.3 quantile to improve universe coverage
    liq_filter = (turnover > turnover.rolling(60).quantile(0.3)).astype(float)

    # 6. Integrated Alpha Construction: Combine signals and scale by volatility
    # Scaled by inverse vol to prioritize low-volatility, high-persistence regimes
    raw_signal = (momentum - vwap_divergence) * regime_filter * liq_filter
    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)

    # 7. Final cross-sectional ranking ensures robust tail performance
    return RANK(scaled_signal)