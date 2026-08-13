from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, RANK, REGBETA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract basic price/volume components from the panel
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')

    # 1. Residualization: Isolate idiosyncratic returns for beta-neutrality
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)

    # 2. Signed VWAP Divergence: Capture directional institutional pressure
    # Signing the divergence targets alpha rather than just volatility
    vwap_spread = (vw - c) / (c + 1e-8)

    # 3. Liquidity: Use 60-day median Amihud for robust liquidity estimation
    amihud = (resid_ret.abs() / (val + 1e-10))
    liquidity_factor = RANK(amihud.rolling(60).median())

    # 4. Abnormal Gap: Detection of overnight price shocks
    gap = (o / c.shift(1)) - 1.0
    gap_abnormal = gap / (gap.rolling(20).std() + 1e-8)

    # 5. Composite signal generation
    # Combine microstructure and liquidity signals with optimized weights
    raw_signal = (vwap_spread * 0.4) + (gap_abnormal * 0.3) - (liquidity_factor * 0.3)

    # 6. Biased Regime Filter: Using FX trend to scale signal amplitude
    # tanh scaling keeps the regime filter within [-1, 1] bounds for safety
    fx_trend = (fx - fx.shift(20)) / (fx.shift(20).abs() + 1e-8)
    regime_filter = np.tanh(fx_trend * 5)

    # 7. Volatility-weighted smoothing to reduce turnover
    # Incorporate Parkinson range to dampen signal in noisy periods
    parkinson = (np.log(h / l) ** 2) / (4 * np.log(2))
    vol_damp = 1.0 / (parkinson.rolling(20).mean() + 1e-8)
    
    # EMA window increased to 20 to lower turnover in line with turnover_reg goal
    smoothed = EMA(raw_signal * regime_filter * vol_damp, 20)

    # 8. Cross-sectional ranking for the final factor distribution
    return RANK(smoothed)