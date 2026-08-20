from __future__ import annotations
import numpy as np
import pandas as pd
from helper import DECAYLINEAR, ZSCORE, REGBETA, EMA, RANK, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core input data for cross-sectional analysis
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Liquidity filter: Retain liquid names to avoid transaction cost slippage
    liq_filter = (turnover.rolling(60).median() > 0.0001).fillna(False)

    # 2. Microstructure: Normalized VWAP divergence to capture mean-reversion pressure
    # Using ZSCORE to prevent volume-spike outliers from dominating the signal
    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * (val / val.rolling(20).mean())
    norm_vwap = ZSCORE(vwap_divergence)

    # 3. Idiosyncratic Momentum & Reversal: Blend 60-day decay momentum with 5-day return reversal
    # Residualizing returns against market index to isolate stock-specific alpha
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 40) # Shortened from 60 for better responsiveness
    reversal = -1.0 * ret.rolling(5).mean() # Introduce short-term reversal component

    # 4. Signal Ensemble: Combine components into a smooth, responsive alpha
    # EMA applied to ensure smoothness while reducing excessive persistence
    raw_signal = EMA(0.6 * momentum + 0.4 * reversal - 0.3 * norm_vwap, 10)

    # 5. Final ranking for cross-sectional consistency and liquidity filtering
    # Applying filter and ZSCORE to ensure consistent output range
    final_signal = ZSCORE(raw_signal) * liq_filter

    return final_signal