from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives from panel
    close = panel['close'].unstack('secid')
    close_lag = close.shift(1)
    open_px = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure: VWAP pressure (close vs vwap)
    vwap_pressure = (close / (vwap + 1e-9)) - 1.0

    # 2. Overnight Gap: Information diffusion scaled by relative volume
    gap = (open_px / close_lag) - 1.0
    vol_rel = vol / (TS_MEAN(vol, 60) + 1e-9)
    gap_signal = gap * vol_rel

    # 3. Parkinson Volatility: Robust intraday range proxy
    # Measures daily noise to dampen signal in high-volatility environments
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(20).mean()
    vol_dampener = 1.0 / (1.0 + RANK(parkinson.pow(0.5)))

    # 4. Liquidity Normalization: Log-turnover ratio
    # Dampens extreme illiquid regimes that create trap assets
    adv120 = TS_MEAN(vol, 120)
    liq_norm = np.log1p(turnover / (adv120 + 1e-6))

    # 5. Composite signal: Combine microstructure, momentum, gap, and liquidity
    raw_signal = (vwap_pressure * 0.3 + gap_signal * 0.7) * liq_norm * vol_dampener

    # 6. Smoothing: 45-day decay to improve persistence before ranking
    # Longer window helps reduce signal turnover and align with market cycle
    decayed_signal = DECAYLINEAR(raw_signal, 45)

    # 7. Final cross-sectional ranking
    # Return ZSCORE of rank to stabilize cross-sectional distribution
    return ZSCORE(RANK(decayed_signal))