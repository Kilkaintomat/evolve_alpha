from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Microstructure: VWAP divergence to capture institutional price pressure
    vwap_divergence = (close / (vwap + 1e-6)) - 1.0
    
    # 2. Overnight Gap: Capture overnight sentiment distinct from intraday momentum
    gap = (open_p / close.shift(1)) - 1.0
    
    # 3. Path-Quality: Residual Parkinson vol to isolate idiosyncratic noise
    parkinson = (np.log(np.maximum(high / (low + 1e-6), 1.0001))**2)
    vol_proxy = EMA(parkinson, 120)
    
    # 4. Momentum: Residual component with 250-bar decay for structural persistence
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 250)

    # 5. Macro-tilt: Combine USDRUB and BRENT momentum for regime modulation
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    brent_mom = (brent / brent.shift(20) - 1.0)
    regime_adj = (1.0 / (fx_vol + 1e-6)) * (1.0 + brent_mom)

    # 6. Integrate signals: momentum, gap risk, and microstructure
    # Combine components with non-linear weighting to reduce turnover
    raw_signal = (momentum - 0.1 * vwap_divergence + 0.5 * gap) * regime_adj
    
    # 7. Quality Filter: AMI-HUD based liquidity filter
    amihud = (ret.abs() / (val + 1e-6)).rolling(60).median()
    liq_filter = 1.0 - RANK(amihud)
    
    # 8. Scale and Transform: Use signed power to dampen outliers and normalize
    scaled_signal = (raw_signal * liq_filter) / (np.sqrt(vol_proxy) + 1e-6)
    transformed_signal = SIGNEDPOWER(scaled_signal, 0.5)
    
    return ZSCORE(transformed_signal)