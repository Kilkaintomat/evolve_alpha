from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for cross-sectional calculation
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')

    # 1. Microstructure Signal: VWAP pressure (Close / VWAP - 1)
    # Captures intraday mean-reversion potential against volume-weighted benchmarks
    vwap_pressure = (close / (vwap + 1e-9)) - 1.0

    # 2. Parkinson Volatility: Intraday range volatility proxy
    # More sensitive to intraday dynamics than ret/vol, improving signal robustness
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(20).mean()
    vol_dampener = 1.0 / (1.0 + parkinson.pow(0.5))

    # 3. Liquidity conditioning: normalize by rolling average turnover
    # Use a longer 120-day window for the ADV denominator to distinguish structural liquidity
    adv_window = TS_MEAN(vol, 120)
    liq_norm = turnover / (adv_window + 1e-6)

    # 4. Signal Synthesis: Combine pressure and range-based volatility
    # Dynamically scale by the dampener to reduce noise in high-volatility regimes
    raw_signal = (vwap_pressure * liq_norm) * vol_dampener

    # 5. Apply decay to reduce signal churn and stabilize turnover
    # Increased window to 45 days to lower trade costs and improve signal persistence
    # DECAYLINEAR balances responsiveness with necessary turnover reduction
    decayed_signal = DECAYLINEAR(raw_signal, 45)

    # 6. Final Ranking: ZSCORE and RANK to ensure cross-sectional neutrality
    # This is critical for downstream projection onto the beta-orthogonal plane
    return ZSCORE(RANK(decayed_signal))