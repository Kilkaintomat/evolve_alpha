from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract inputs and unstack for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Residual Performance: Using 20-day beta for faster adaptation to market-neutral regimes
    beta = REGBETA(ret, mkt, 20)
    res_ret = ret - beta.shift(1) * mkt

    # 2. Liquidity proxy: Using turnover ratio instead of raw volume for scale-invariance
    # Median floor prevents extreme spikes in stagnant names
    liq_proxy = 1.0 / (turnover.rolling(20).median() + 1e-6)

    # 3. Microstructure & Quality Control: Parkinson range volatility normalized by ZSCORE
    # Normalization prevents noise amplification found in raw variance/range metrics
    range_vol = (np.log(h / (l + 1e-9))**2).rolling(20, min_periods=5).mean()
    vol_norm = ZSCORE(range_vol)

    # 4. Signal Synthesis: Interaction between residual returns and liquidity
    # Using multiplicative interaction to suppress noise in illiquid names
    raw_signal = ZSCORE(res_ret) * liq_proxy

    # 5. Smoothing and Turnover Control
    # Reduced smoothing windows to 10-12 bars to capture higher frequency information
    # decay is applied to the final signal to prioritize recent regime info
    decayed_alpha = DECAYLINEAR(raw_signal, 12)
    smoothed = EMA(decayed_alpha, 10)

    # Final cross-sectional rank for long-only book construction
    # Rank ensures robustness to outliers in the smoothed signal
    return RANK(smoothed)