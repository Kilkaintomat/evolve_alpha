from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    # Using adj_close for return calculations to ensure dividend-adjusted consistency
    close = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    # Standard volatility proxy for normalization
    std_ret = ret.rolling(20).std() + 1e-9

    # 1. Residualized Return for beta-neutrality
    # Capture stock-specific alpha by removing market beta exposures at the daily level
    beta = REGBETA(ret, mkt_ret, 250)
    resid_ret = ret - beta.shift(1) * mkt_ret

    # 2. Lead-Lag Mechanism
    # Capture cross-sectional idiosyncratic momentum by relating current residuals to lagged market shocks
    # This mechanism identifies stocks that react with a lag to systemic market information
    lead_lag = resid_ret * mkt_ret.shift(1)

    # 3. Volatility Normalization
    # Use a volatility-normalized Z-score instead of inverse scaling to maintain signal stability across regimes
    raw_signal = lead_lag / std_ret

    # 4. Temporal Smoothing
    # 20-bar DECAYLINEAR reduces high-frequency noise without the lag penalty of long EMA windows
    # This balances signal responsiveness with the objective of reducing turnover costs
    smoothed = DECAYLINEAR(raw_signal, 20)

    # 5. Final Cross-Sectional Ranking
    # ZSCORE(RANK) ensures a stable, uniform distribution suitable for beta-neutral projection
    # This final transformation provides the robust ranking required by the harness
    return ZSCORE(RANK(smoothed))