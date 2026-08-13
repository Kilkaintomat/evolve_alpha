from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, REGBETA, EMA, TS_STD, RANK, ZSCORE, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data components
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Volume-weighted VWAP divergence to capture institutional pressure
    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)

    # 2. Parkinson volatility: Intraday dispersion, smoothed dynamically
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    # Vol-of-vol penalty: dampen signal when volatility itself is accelerating
    vol_of_vol = TS_STD(vol_proxy, 20)
    vol_penalty = 1.0 / (1.0 + ZSCORE(vol_of_vol).clip(0, None))

    # 3. Residual Momentum: 90-day decay-weighted idiosyncratic trend
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 90)

    # 4. Macro-regime filter: Non-linear response to USDRUB volatility spikes
    macro_vol = TS_STD(usdrub, 30)
    macro_rel = macro_vol / (macro_vol.rolling(252).mean() + 1e-9)
    regime_filter = 1.0 / (1.0 + SIGNEDPOWER(macro_rel, 2.0))

    # 5. Liquidity Filter: Use 30th percentile to balance coverage and slippage
    liq_filter = (turnover > turnover.rolling(60).quantile(0.3)).astype(float)

    # 6. Integrated Alpha Construction with Dynamic Interaction
    # Interaction: scale reversal component by momentum trend intensity to handle regime-dependent mean reversion
    raw_signal = (momentum - 0.5 * vwap_divergence * (1.0 + RANK(momentum))) * regime_filter * liq_filter * vol_penalty
    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)

    # 7. Final cross-sectional ranking ensures tail performance
    return RANK(EMA(scaled_signal, 10))