from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MAX, TS_MIN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Microstructure: Dynamic VWAP divergence
    # Scale by rolling dispersion to prioritize high-conviction price pressure
    vwap_div = ((close / (vwap + 1e-6)) - 1.0)
    div_conviction = TS_STD(vwap_div, 20)
    vwap_pressure = vwap_div / (div_conviction + 1e-6)
    
    # 2. Path Quality: Proximity to 60-bar High/Low to detect over-extension
    # Captures behavioral mean-reversion/over-extension signals
    high_60 = TS_MAX(close, 60)
    low_60 = TS_MIN(close, 60)
    path_quality = (close - low_60) / (high_60 - low_60 + 1e-6)

    # 3. Residual Momentum: Idiosyncratic component with long-horizon decay
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 252)

    # 4. Enhanced Macro-tilt: Combine USDRUB and BRENT regime indicators
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    brent_mom = DECAYLINEAR(brent / brent.shift(1) - 1.0, 60)
    regime_adj = (1.0 / (fx_vol + 1e-6)) * (1.0 + brent_mom)

    # 5. Composite Signal: Momentum, path-quality, and dynamic microstructure pressure
    # Integrate path quality with a slight reversal bias to differentiate from pure momentum
    raw_signal = (momentum + 0.15 * path_quality - 0.2 * vwap_pressure) * regime_adj
    
    # 6. Continuous Liquidity Weighting
    amihud = (ret.abs() / (val + 1e-6)).rolling(60).median()
    liq_rank = RANK(amihud)
    liq_weight = 1.0 / (1.0 + np.exp(10 * (liq_rank - 0.5)))
    
    # 7. Final Signal Construction: Smoothed and normalized
    final_signal = EMA(raw_signal * liq_weight, 5)
    return ZSCORE(final_signal)