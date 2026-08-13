from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, SCALE, REGBETA, RSQUARE_T, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Microstructure: Normalized overnight gap with relative volume factor
    # Adding a volume-shock component to capture liquidity-driven overnight anomalies
    vol_ma20 = vol.rolling(20).mean() + 1e-9
    vol_shock = vol / vol_ma20
    overnight_gap = np.log(o / (c.shift(1) + 1e-9)) * SCALE(vol_shock)
    gap_signal = EMA(SCALE(overnight_gap), 60)

    # 2. Path Quality: Reactive trend consistency
    # Parkinson vol provides a stable denominator for trend quality estimation
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(20, min_periods=10).mean()
    trend_quality = RSQUARE_T(c, 60) / (parkinson + 1e-9)
    trend_signal = EMA(SCALE(trend_quality), 60)

    # 3. Residualized Momentum: Idiosyncratic return isolation
    # Using beta-neutralized 60-day return momentum
    momentum = (c / c.shift(60) - 1)
    beta = REGBETA(momentum, mkt_ret, 60)
    res_mom = momentum - beta.shift(1) * mkt_ret
    mom_signal = EMA(SCALE(res_mom), 60)

    # 4. Adaptive Regime Logic: Market volatility-tanh mapping
    # Using tanh to create a bounded, smooth regime mask
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(2.0 * EMA(mkt_ret, 60) / mkt_vol)

    # 5. Synthesis: Component-level smoothed signals for consistency
    # Weighted mix of components to balance microstructure, momentum, and trends
    raw_signal = (0.3 * trend_signal + 0.4 * mom_signal + 0.3 * gap_signal)
    
    # 6. Risk-Adjusted Ranking: Applying regime mask
    # Final signal smoothed again and ranked for long-only book stability
    final_signal = EMA(raw_signal, 120) * regime_mask
    
    return RANK(final_signal)