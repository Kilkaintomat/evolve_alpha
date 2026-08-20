from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core pricing and liquidity inputs
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    ruonia = panel['ruonia'].unstack('secid')

    # 1. Microstructure: Improved Gap-Reversal mechanism
    # Using gap sign relative to prior performance to capture mean-reversion
    prev_c = c.shift(1)
    gap = o / (prev_c + 1e-9) - 1
    overnight_gap = RANK(-gap * np.sign(ret.rolling(5).mean()))

    # 2. Liquidity: Corwin-Schultz spread proxy
    # Measures transaction cost frictions to identify undervalued/mispriced assets
    beta_cs = (np.log(high / (low + 1e-9))**2).rolling(5).sum()
    spread = (2 * (np.exp(np.sqrt(beta_cs)) - 1)) / (1 + np.exp(np.sqrt(beta_cs)))
    liquidity_filter = RANK(-spread)

    # 3. Path Quality: Hybrid trend consistency
    # Using Parkinson volatility to normalize trend strength
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    parkinson = log_range.rolling(60).mean()
    trend_consistency = RANK(RSQUARE_T(c, 120) / (parkinson + 1e-9))

    # 4. Macro-Regime Mask: Sensitivity to RUONIA changes
    # Filter signal during periods of interest rate volatility
    rate_shock = ruonia.diff(20)
    regime_mask = np.tanh(-rate_shock / (rate_shock.rolling(60).std() + 1e-9))

    # 5. Signal Synthesis
    # Blend components to balance liquidity and trend-following
    raw_signal = (0.4 * trend_consistency + 0.3 * overnight_gap + 0.3 * liquidity_filter)

    # 6. Adaptive Smoothing: Extended window to 200 to reduce signal turnover
    # Aligns with recency-weighted fitness while penalizing high churn
    smoothed_signal = DECAYLINEAR(raw_signal, 200) * regime_mask

    # 7. Final Volatility Adjustment
    # Scale by Parkinson volatility to prioritize assets with stable price behavior
    std_adj = np.sqrt(parkinson) + 1e-9
    final_signal = smoothed_signal / std_adj

    # Rank final cross-section for participation
    return RANK(final_signal)