from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, RSQUARE_T, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives needed for signal calculation
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure component: Parkinson vol (20d) for responsive volatility scaling
    parkinson_vol = (np.log(h / (l + 1e-9))**2) / (4 * np.log(2))
    vol_adj = parkinson_vol.rolling(20).mean().pow(0.5) + 1e-6

    # 2. Price Pressure: Normalized intraday movement (c-o) isolated by volatility to capture directional bias
    intraday_pressure = (c - o) / (vol_adj + 1e-6)

    # 3. Idiosyncratic component: Beta residual (250d) to ensure B2 book neutrality
    beta = REGBETA(ret, mkt, 250)
    residual = ret - beta.shift(1) * mkt

    # 4. Liquidity Filter: Amihud shock proxy (20d vs 60d) to suppress noise in low-volume periods
    amihud = ret.abs() / (turnover + 1e-6)
    liq_filter = (amihud.rolling(20).mean() < amihud.rolling(60).mean()).astype(float)

    # 5. Trend quality: RSQUARE_T normalized by volatility to focus on predictable price action
    trend_consistency = RSQUARE_T(c, 20) / (vol_adj + 1e-6)

    # 6. Relative Volume: Gate signal by volume activity to avoid illiquid price noise
    med_turnover = turnover.rolling(60).median()
    rel_volume = (turnover / (med_turnover + 1e-9)).clip(0, 2)

    # 7. Composite Alpha: Combine pressure and residual signal, filtered by liquidity and trend quality
    # Interaction with relative volume helps dampen signals during stagnant liquidity regimes
    raw_signal = (intraday_pressure + ZSCORE(residual)) * liq_filter * trend_consistency * rel_volume
    
    # 8. Temporal Smoothing: Faster DECAYLINEAR(20) balances signal persistence vs turnover churn
    smoothed = DECAYLINEAR(raw_signal, 20)

    # 9. Return cross-sectional rank for stable beta-neutral book construction
    return RANK(smoothed)