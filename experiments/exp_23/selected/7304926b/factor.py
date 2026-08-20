from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RSQUARE_T, RANK, REGBETA, EMA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Idiosyncratic Residuals: Isolate alpha from beta regimes
    # Using 60-day window to remain responsive to beta sensitivity changes
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)

    # 2. Trend Curvature: Detect trend exhaustion
    # Comparing short-term and long-term trend persistence to identify potential reversals
    fast_trend = RSQUARE_T(c, 20)
    slow_trend = RSQUARE_T(c, 120)
    trend_curvature = fast_trend / (slow_trend + 1e-6)

    # 3. Macro-Conditioned Tilt: Align residuals with FX trend
    # Interacting with USDRUB to capture structural sensitivity to currency regime shifts
    fx_trend = (usdrub / usdrub.shift(20) - 1.0).rolling(60).mean()
    macro_tilt = resid_ret * fx_trend.iloc[-1] if isinstance(fx_trend, pd.Series) else resid_ret * fx_trend

    # 4. Volatility Normalization: Parkinson range for dispersion
    # Using 60-day smoothing to prevent extreme volatility spikes from corrupting signal
    parkinson = (np.log(np.maximum(h / (l + 1e-6), 1.0001))**2).rolling(60).mean()
    vol_norm = 1.0 / (np.sqrt(parkinson) + 1e-4)

    # 5. Composite Signal: Combine curvature, macro-residuals, and liquidity adjustments
    # Liquidity check via val to ensure quality participation in the rank-ordering
    amihud = resid_ret.abs() / (val + 1e-8)
    liq_adj = 1.0 - RANK(amihud.rolling(60).mean())

    raw_signal = trend_curvature * macro_tilt * vol_norm * liq_adj

    # 6. Final Smoothing: Apply exponential decay to reduce turnover
    # Smoothing the rank-output ensures signal persistence across days
    final_signal = EMA(raw_signal, 10)

    return RANK(final_signal)