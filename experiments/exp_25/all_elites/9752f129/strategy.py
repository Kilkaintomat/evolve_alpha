from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, ZSCORE, CORR, SHIFT, EMA, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core data for price-volume and macro analytics
    c = panel['close'].unstack('secid')
    v = panel['turnover'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Price-Volume interplay: 60-day decayed correlation between returns and volume
    # This captures liquidity-driven trends; DECAYLINEAR provides a stable horizon
    price_ret = c.pct_change(fill_method=None)
    pv_corr = DECAYLINEAR(CORR(price_ret, v, 60), 60)

    # 2. Macro conditioning: 60-day FX trend provides a regime-switching sentiment tilt
    fx_trend = (fx / SHIFT(fx, 60)) - 1.0
    
    # 3. Volatility adaptation: Use Parkinson-like range to adjust the signal for market noise
    # High volatility suggests lower information persistence; scale the signal accordingly
    vol_adj = (h - l) / c
    vol_damp = 1.0 / (1.0 + RANK(vol_adj).rolling(20).mean())

    # 4. Integrate components into a continuous signal
    # We avoid binary gates to keep signal turnover manageable and information decay smooth
    raw_signal = pv_corr * fx_trend * vol_damp

    # 5. Temporal smoothing: EMA filter reduces churn and extends the decay_horizon
    # The alpha=0.1 filter heavily dampens daily noise while keeping the structural signal
    smoothed_signal = EMA(raw_signal, span=10)

    # 6. Cross-sectional normalization for rank-based selection
    # ZSCORE forces the output into a stationarity-friendly distribution for the long-only book
    return ZSCORE(smoothed_signal)