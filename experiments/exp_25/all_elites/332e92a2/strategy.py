from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, CORR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data for microstructure and reversal analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Volatility-adjusted intraday surprise
    # Use log-range (Parkinson) to scale gaps without return-noise distortions
    volatility = np.log((high / (low + 1e-9)) + 1e-9) / (4 * np.log(2))
    gap = (open_p / close.shift(1)) - 1.0
    # Normalize gap by volatility to focus on unexpected price shifts
    gap_signal = gap / (volatility + 1e-4)
    
    # 2. Abnormal volume for liquidity conditioning
    # Identify potential exhaustion in regimes of extreme volume
    adv60 = TS_MEAN(volume, 60)
    abn_vol = volume / (adv60 + 1e-9)
    
    # 3. Execution pressure: VWAP-close divergence
    # Standard friction metric to identify institutional entry/exit pressure
    vwap_pressure = (close / (vwap + 1e-9)) - 1.0
    
    # 4. Short-term momentum component
    # Capture 5-day drift to handle momentum-driven regimes not covered by reversals
    mom5 = (close / close.shift(5)) - 1.0
    
    # 5. Non-linear interaction between gap and pressure
    # Use cross-sectional ranks to emphasize stocks with extreme signals in both
    # This prevents raw volatility levels from dominating the alpha
    interact = RANK(gap_signal) * RANK(vwap_pressure)
    
    # 6. Integrated signal
    # Combine interaction with momentum and liquidity weight
    # We use rank normalization to ensure stationarity across market regimes
    raw_factor = RANK(interact) + RANK(mom5) * RANK(abn_vol)
    
    # 7. Final cross-sectional rank
    # RANK ensures robustness and keeps turnover within reasonable bounds
    return RANK(raw_factor)