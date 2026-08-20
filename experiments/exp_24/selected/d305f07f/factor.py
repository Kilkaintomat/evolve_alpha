from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price/volume data extraction
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Normalized overnight gap signal, reduced weight to suppress turnover
    overnight_gap = ZSCORE(np.log((o / (c.shift(1) + 1e-9)).clip(0.95, 1.05)))

    # 2. Corwin-Schultz Spread Proxy: Reactive microstructure friction estimation
    # Using a 10-day window to react faster to liquidity shocks
    hl_ratio = (high / (low + 1e-9)).clip(1, 2)
    cs_spread = hl_ratio.rolling(10).mean()

    # 3. Path Quality: Parkinson-vol-normalized trend consistency
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 4. Liquidity-Conditioned Momentum
    # Uses abnormal turnover to identify high-conviction institutional moves
    abnormal_turnover = turnover / (turnover.rolling(20).mean() + 1e-9)
    mom_weighted = RANK((c / c.shift(60) - 1)) * RANK(abnormal_turnover) * RANK(-cs_spread)

    # 5. Liquidity-Beta Component: Measuring sensitivity to market liquidity shocks
    # This helps Differentiate alpha from momentum
    liq_beta = REGBETA(abnormal_turnover, mkt_ret, 60)
    
    # 6. Adaptive Regime Filter: tanh scaling for stability
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    mkt_z = (mkt_ret.rolling(60).mean() / mkt_vol).clip(-2, 2)
    regime_mask = np.tanh(mkt_z)

    # 7. Signal Synthesis with reduced high-turnover influence
    raw_signal = (0.4 * trend_consistency + 0.4 * RANK(mom_weighted) + 0.2 * overnight_gap)
    # Apply liquidity-beta adjustment to dampen signal during liquidity-sensitive regimes
    smoothed_signal = DECAYLINEAR(raw_signal, 120) * regime_mask * (1.0 - 0.2 * RANK(liq_beta))
    
    # 8. Volatility adjustment: Standardized ZSCORE-based dampening, tightened window to 60d
    std_adj = ret.rolling(60, min_periods=20).std() + 1e-9
    final_signal = smoothed_signal / (1.0 + ZSCORE(std_adj).clip(0, 3))
    
    # Final cross-sectional rank for stable long-only book participation
    return RANK(final_signal)