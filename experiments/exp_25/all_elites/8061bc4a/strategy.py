from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, RANK, CORR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data for cross-sectional processing
    # High-quality technical features used for structural signal extraction
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Structural Volatility: Parkinson range volatility smoothed over 500 days
    # Using long windows to ensure signal stability and reduce turnover churn
    parkinson = np.log((h / (l + 1e-9))**2)
    norm_vol = parkinson / (parkinson.rolling(500).mean() + 1e-9)

    # 2. Structural Liquidity: Amihud friction smoothed over 500 days
    # Persistent liquidity metrics help avoid the 'noise' of short-term volume spikes
    amihud = EMA(ret.abs() / (turnover + 1e-9), 500)

    # 3. Beta-mispricing: Lead-lag alpha using a long-term rolling correlation
    # Captures fundamental sensitivity to market movements over a 252-day horizon
    beta_proxy = CORR(ret, SHIFT(mkt, 1), 252)

    # 4. Regime Conditioning: Non-linear filter based on MKT volatility
    # Dampen exposure during high-volatility regimes using a threshold trigger rather than linear scaling
    mkt_vol = mkt.rolling(60).std()
    regime_filter = (mkt_vol < mkt_vol.rolling(252).median()).astype(float)

    # 5. Composite Alpha Construction
    # Using additive ZSCORE normalization for robust feature fusion
    # We prefer low-friction, low-volatility names with specific market-beta signatures
    raw_signal = (ZSCORE(beta_proxy) - ZSCORE(amihud) - ZSCORE(norm_vol)) * regime_filter

    # 6. Final output: Rank to ensure cross-sectional robustness
    # Rank-based ordering is inherently invariant to extreme outlier magnitude
    return RANK(raw_signal)