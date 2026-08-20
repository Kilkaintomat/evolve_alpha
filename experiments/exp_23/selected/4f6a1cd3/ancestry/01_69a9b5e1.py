from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, SIGNEDPOWER, SCALE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core components for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')

    # 1. Microstructure friction: Parkinson range / turnover interaction
    # Measures intraday price range relative to volume, proxy for execution stress
    parkinson = np.log(high / low.replace(0, 1e-8))**2
    micro_friction = (parkinson / (turnover + 1e-9))

    # 2. Institutional pressure: VWAP divergence
    # Relative deviation from VWAP signals institutional liquidity-driven price movement
    vwap_spread = (close - vwap) / (vwap + 1e-9)

    # 3. Macro-Conditioning: FX-trend filter
    # Captures regime-specific alpha by conditioning on the 20-day USDRUB momentum
    fx_trend = (fx - fx.shift(20)) / (fx.shift(20).abs() + 1e-8)
    regime_filter = np.sign(fx_trend)

    # 4. Alpha formulation: Combine friction and pressure with non-linear power scaling
    # Signed power amplifies high-conviction signals and reduces noise in tails
    raw_alpha = SIGNEDPOWER(vwap_spread, 2) * RANK(micro_friction) * regime_filter

    # 5. Residualization: Isolate idiosyncratic component from beta
    # Use 60-day window to remain responsive to market regime shifts
    beta = REGBETA(ret, mkt, 60)
    resid_alpha = raw_alpha - (beta.shift(1) * mkt)

    # 6. Volatility Scaling: Rank-based scaling to normalize distributions
    # Avoids TS_STD sensitivity and stabilizes the signal for ranking
    scaled_alpha = SCALE(resid_alpha)

    # 7. Smoothing: Increase decay to 60 days to lower turnover
    # Aligns with structural information decay and reduces regularizer penalty
    smoothed = DECAYLINEAR(scaled_alpha, 60)

    # 8. Final Output: RANK-based consistency for cross-sectional superiority
    return RANK(smoothed)