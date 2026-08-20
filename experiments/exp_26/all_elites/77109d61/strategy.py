from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core price primitives for cross-sectional processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Trend Momentum: 252-day DECAYLINEAR to improve persistence and reduce churn
    # Using 252 days captures longer-term institutional drift more reliably
    vol_conviction = EMA(vol, 60) / (TS_MEAN(vol, 252) + 1e-9)
    trend = DECAYLINEAR(ret * vol_conviction, 252)

    # 2. Vol-Liq Gate with added Macro Regime Conditioning
    # Parkinson range combined with liquidity ratio to penalize unstable regimes
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    liq_ratio = turnover / (TS_MEAN(turnover, 60) + 1e-9)
    
    # Macro gate: Normalize FX volatility trend to dampen signals during macro stress
    usd_vol = usdrub.pct_change().abs().rolling(60).std()
    macro_gate = 1.0 / (1.0 + RANK(usd_vol))
    
    # Synthesis of volatility, liquidity, and macro conditions
    vol_liq_macro_gate = 1.0 / (1.0 + RANK(parkinson) + (1.0 / (liq_ratio + 1e-9))) * macro_gate

    # 3. Microstructure Filter: Close-to-VWAP divergence proxy
    # Mean-reverting signal to hedge against momentum extremes
    micro_reversion = (close / (vwap + 1e-9)) - 1.0

    # 4. Signal Synthesis: Combine trend with Microstructure and Vol-gate
    # ZSCORE ensures robust cross-sectional balancing before scaling
    raw_signal = (0.7 * ZSCORE(trend) - 0.3 * ZSCORE(micro_reversion)) * vol_liq_macro_gate

    # 5. Final Ranking for Beta-Neutral book execution
    # Ensures a neutral cross-sectional distribution for the harness
    return RANK(raw_signal)