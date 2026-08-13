from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Smoothed Trend Momentum: 252-day DECAYLINEAR to improve persistence and decrease churn
    vol_conviction = EMA(vol, 60) / (TS_MEAN(vol, 252) + 1e-9)
    trend = DECAYLINEAR(ret * vol_conviction, 252)

    # 2. Overnight Gap Alpha: Institutional flow indicator
    overnight_gap = (open_p / close.shift(1)) - 1.0

    # 3. Microstructure & Quality Control: Parkinson range vol normalized by liquidity
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    liq_ratio = turnover / (TS_MEAN(turnover, 60) + 1e-9)
    vol_liq_gate = 1.0 / (1.0 + RANK(parkinson) - RANK(liq_ratio))

    # 4. Macro-Regime Gate: Dampen signals during FX volatility spikes to improve Martin recency
    usd_vol = usdrub.pct_change().rolling(60).std()
    macro_gate = 1.0 - RANK(usd_vol)

    # 5. Microstructure Reversion: Close-to-VWAP divergence proxy
    micro_reversion = (close / (vwap + 1e-9)) - 1.0

    # 6. Signal Synthesis: Combine with higher exponents to keep tail rankings informative
    raw_signal = (0.5 * SIGNEDPOWER(ZSCORE(trend), 0.8) + 
                  0.3 * SIGNEDPOWER(ZSCORE(overnight_gap), 0.8) - 
                  0.2 * SIGNEDPOWER(ZSCORE(micro_reversion), 0.8)) * vol_liq_gate * macro_gate

    # 7. Smoothing: EMA applied to final signal to reduce daily churn and improve consistency
    smoothed_signal = EMA(raw_signal, 5)

    # 8. Final Ranking
    return RANK(smoothed_signal)