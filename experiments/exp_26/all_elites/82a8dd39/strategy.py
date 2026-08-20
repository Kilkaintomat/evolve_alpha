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

    # 1. Smoothed Trend Momentum: 252-day DECAYLINEAR to lower churn and stabilize signal.
    vol_conviction = EMA(vol, 60) / (TS_MEAN(vol, 252) + 1e-9)
    trend = DECAYLINEAR(ret * vol_conviction, 252)

    # 2. Overnight Gap Alpha: Captures institutional flow differences overnight vs intraday.
    overnight_gap = (open_p / close.shift(1)) - 1.0

    # 3. Microstructure & Quality Control: Parkinson range vol normalized by liquidity.
    # High turnover relative to historical average suggests liquidity, which we favor.
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    liq_ratio = turnover / (TS_MEAN(turnover, 60) + 1e-9)
    
    # Combined gate: restrict signals from illiquid/high-volatility names to improve execution.
    vol_liq_gate = 1.0 / (1.0 + RANK(parkinson) - RANK(liq_ratio))

    # 4. Microstructure Reversion: Close-to-VWAP divergence proxy.
    micro_reversion = (close / (vwap + 1e-9)) - 1.0

    # 5. Signal Synthesis: Combine trend, gap, and mean-reversion with non-linear scaling.
    # Using SIGNEDPOWER(0.5) to sharpen tail rankings while preserving sign.
    raw_signal = (0.5 * SIGNEDPOWER(ZSCORE(trend), 0.5) + 
                  0.3 * SIGNEDPOWER(ZSCORE(overnight_gap), 0.5) - 
                  0.2 * SIGNEDPOWER(ZSCORE(micro_reversion), 0.5)) * vol_liq_gate

    # 6. Final Ranking for Beta-Neutral book execution.
    return RANK(raw_signal)