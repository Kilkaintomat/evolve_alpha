from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core pricing and volume inputs
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Normalized overnight gap signal
    # Preserving gap capture with tightened clipping to reduce outlier sensitivity
    prev_c = c.shift(1)
    overnight_gap = ZSCORE(np.log((o / (prev_c + 1e-9)).clip(0.95, 1.05)))

    # 2. Path Quality: Parkinson-vol-normalized trend consistency
    # Measures trend smoothness against realized intraday range friction
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    parkinson = log_range.rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Mechanism Expansion: Amihud liquidity proxy
    # Downweighting illiquid assets to prefer high-turnover, lower-slippage symbols
    amihud = (ret.abs() / (val + 1e-9)).rolling(252).mean()
    liquidity_filter = 1.0 / (1.0 + amihud.rank(axis=1))

    # 4. Price-Volume Divergence: Captures flow-based exhaustion
    # Using 60-bar window to align with structural trend components
    price_vol_corr = ret.rolling(60).corr(vol.pct_change(1))
    divergence_factor = RANK(-price_vol_corr)

    # 5. Adaptive Regime Filter: Continuous sigmoid dampener
    # Normalizes across market-wide stress measures to reduce exposure during high volatility
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    mkt_mom = mkt_ret.rolling(20).mean()
    regime_mask = np.tanh(2.0 * mkt_mom / mkt_vol)

    # 6. Signal Synthesis: Balanced combination of trend, gap, divergence, and liquidity
    raw_signal = (0.3 * trend_consistency + 0.25 * overnight_gap + 0.25 * divergence_factor + 0.2 * liquidity_filter)

    # 7. Smoothing: Balanced decay to reduce turnover while keeping signal fresh
    # Using longer decay to ensure rank_autocorr > 0.9
    smoothed_signal = (0.5 * DECAYLINEAR(raw_signal, 252) + 0.5 * DECAYLINEAR(raw_signal, 504)) * regime_mask

    # 8. Volatility-of-Volatility Dampener: Combined Parkinson + Return STD adjustment
    # Normalizing by dual-source volatility to ensure stable rank distribution
    std_adj = np.sqrt(log_range.rolling(60, min_periods=20).mean()) + TS_STD(ret, 60) + 1e-9
    final_signal = smoothed_signal / (1.0 + std_adj)

    # Final cross-sectional rank for long-only book participation
    return RANK(final_signal)