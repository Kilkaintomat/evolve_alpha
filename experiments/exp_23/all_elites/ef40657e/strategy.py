from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Macro Regime Adjustment: Scaled log inverse volatility
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    oil_vol = (brent / brent.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (np.log1p(fx_vol + oil_vol) + 1e-4)

    # 2. Institutional Flow: VWAP divergence with direct liquidity penalty
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    amihud = ret.abs() / (val + 1e-6)
    liq_penalty = RANK(-amihud.rolling(60).median())
    vwap_signal = vwap_div * liq_penalty

    # 3. Hybrid Momentum: Idiosyncratic component with adaptive decay
    # Extended windows to 180 days to reduce noise and turnover
    beta_long = REGBETA(ret, mkt, 60)
    beta_short = REGBETA(ret, mkt, 5)
    resid_ret = ret - (beta_long.shift(1) * mkt)
    mom_long = DECAYLINEAR(resid_ret, 180)
    rev_short = -DECAYLINEAR(resid_ret, 20)
    momentum = 0.7 * mom_long + 0.3 * rev_short

    # 4. Volatility Normalization: Parkinson range and Vol-of-Vol penalty
    park = np.log(np.maximum(high / (low + 1e-8), 1.0001))**2
    vol_proxy = EMA(park, 90)
    # Vol-of-vol to penalize high-dispersion lottery stocks
    vov = TS_STD(park, 20)
    
    # 5. Composite Alpha Construction
    raw_signal = (momentum - 0.15 * vwap_signal) * regime_adj
    # Normalization by volatility and vov to ensure robust scaling
    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 0.5 * vov + 1e-6)

    # 6. Rank output for stability in long-only book
    return RANK(scaled_signal)