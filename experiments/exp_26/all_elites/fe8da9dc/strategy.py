from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core market primitives from the provided panel
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure Signal: VWAP pressure
    # Measures intraday reversion potential relative to volume-weighted benchmarks
    vwap_pressure = (close / (vwap + 1e-9)) - 1.0

    # 2. Parkinson Volatility Dampener
    # Parkinson range (log(H)-log(L))^2 as a more robust daily volatility proxy than ret.std()
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(20).mean()
    vol_dampener = 1.0 / (1.0 + RANK(parkinson.pow(0.5)))

    # 3. Non-linear Liquidity Conditioning
    # Logarithmic transform of turnover ratio to dampen outlier liquidity impacts
    adv120 = TS_MEAN(vol, 120)
    liq_norm = np.log1p(turnover / (adv120 + 1e-6))

    # 4. Volatility-Adjusted Returns
    # Normalize returns by 20d rolling standard deviation to equalize signal
    vol_adj_ret = ret / (ret.rolling(20).std() + 1e-9)

    # 5. Signal Synthesis
    # Combine microstructure pressure, liquidity, and vol-adjusted momentum
    raw_signal = (vwap_pressure * 0.4 + vol_adj_ret * 0.6) * liq_norm * vol_dampener

    # 6. Smoothing with reduced decay
    # Reduced decay window to 30 to improve responsiveness and reduce turnover drag
    decayed_signal = DECAYLINEAR(raw_signal, 30)

    # 7. Final Ranking
    # Rank-transform to ensure cross-sectional stability for beta-neutral projection
    return ZSCORE(RANK(decayed_signal))