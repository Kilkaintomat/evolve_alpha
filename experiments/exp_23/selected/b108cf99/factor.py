from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for efficient cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Microstructure: Smooth VWAP divergence to isolate persistent price pressure
    # Rolling 5-day mean reduces high-frequency noise and turnover
    vwap_div = ((close / (vwap + 1e-6)) - 1.0).rolling(5).mean()
    
    # 2. Overnight-Intraday Decomposition: Capture gap risk
    # Overnight gap vs intraday move to diversify alpha away from simple momentum
    gap = (open_p / close.shift(1)) - 1.0
    intraday = (close / open_p) - 1.0
    gap_signal = gap - intraday

    # 3. Path-Quality: Residual Parkinson vol to isolate idiosyncratic noise
    parkinson = (np.log(np.maximum(high / (low + 1e-6), 1.0001))**2)
    vol_proxy = EMA(parkinson, 120)
    
    # 4. Momentum: Residual component with 250-bar decay for structural trend following
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 250)

    # 5. Macro-tilt: Combine USDRUB and BRENT momentum to adjust for regimes
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    brent_mom = (brent / brent.shift(20) - 1.0)
    regime_adj = (1.0 / (fx_vol + 1e-6)) * (1.0 + brent_mom)

    # 6. Integrate signals
    raw_signal = (momentum - 0.1 * vwap_div + 0.05 * gap_signal) * regime_adj
    
    # 7. Quality Filter: AMI-HUD based liquidity filter
    amihud = (ret.abs() / (val + 1e-6)).rolling(60).median()
    liq_filter = 1.0 - RANK(amihud)
    
    # 8. Scale by vol proxy to handle regime-volatility
    scaled_signal = (raw_signal * liq_filter) / (np.sqrt(vol_proxy) + 1e-6)
    
    # 9. Signed power transformation to dampen outlier sensitivity
    # Final ranking for stable long-only book allocation
    return RANK(SIGNEDPOWER(scaled_signal, 0.5))