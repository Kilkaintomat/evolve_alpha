from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core pricing and volume inputs
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Normalized overnight gap signal using RANK for robustness
    overnight_gap = np.log((o / (prev_c + 1e-9)).clip(0.9, 1.1))
    gap_signal = RANK(overnight_gap)

    # 2. Liquidity Alpha: Cross-sectional liquidity-beta to market-wide Amihud shocks
    # Measures how sensitive a stock's turnover is to the market-wide liquidity index
    mkt_turnover = turnover.mean(axis=1)
    mkt_amihud_shock = mkt_turnover.pct_change()
    liq_beta = REGBETA(turnover, mkt_amihud_shock, 60)
    liq_signal = RANK(liq_beta)

    # 3. Momentum: Volume-Weighted Momentum using RANK to suppress extreme outliers
    vol_ma = vol.rolling(60).mean()
    mom_weighted = (c / c.shift(60) - 1) * RANK(vol_ma)
    
    # 4. Adaptive Regime Filter: Market volatility-normalized signal conditioning
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(2.0 * EMA(mkt_ret, 60) / mkt_vol)

    # 5. Signal Synthesis: Weighted combination using robust RANK components
    raw_signal = (0.2 * RANK(mom_weighted) + 0.3 * gap_signal + 0.5 * liq_signal)
    
    # 6. Recursive Smoothing: EMA(120) for high signal persistence and turnover reduction
    smoothed_signal = EMA(raw_signal, 120) * regime_mask
    
    # 7. Volatility adjustment: 60-day EMA volatility to scale signals by current risk
    # Faster adaptation to volatility regime shifts improves tail-risk responsiveness
    std_adj = EMA(ret.rolling(20).std(), 60) + 1e-9
    final_signal = smoothed_signal / std_adj
    
    # Return cross-sectional rank for orderly long-only book participation
    return RANK(final_signal)