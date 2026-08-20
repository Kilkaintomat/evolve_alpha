from __future__ import annotations
import pandas as pd
from helper import EMA, ZSCORE, SHIFT, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for cross-sectional operations
    adj_close = panel['adj_close'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Liquidity-adjusted Momentum: Normalize returns by a 60-bar turnover ratio
    # This suppresses noise from illiquid stocks and emphasizes conviction-driven trends
    turnover_avg = turnover.rolling(60).mean()
    liquid_momentum = (ret.rolling(60).mean()) / (turnover / (turnover_avg + 1e-9))

    # 2. Brent-Beta exposure: Sensitivity to Brent innovations
    # Captures structural energy-related risk, providing a robust macro-alignment
    # Window of 60 periods for stable beta estimation
    brent_beta = REGBETA(ret, brent.pct_change(1), 60)
    
    # 3. Factor Construction: Apply Brent-beta modulation to the momentum signal
    # We shift beta by 1 to avoid look-ahead and align with the next bar's expected residual performance
    factor = liquid_momentum * brent_beta.shift(1)

    # 4. Smoothing: EMA 60 reduces signal churn to align with cost profile, targeting turnover < 20
    smoothed_factor = EMA(factor, 60)

    # 5. Final Cross-sectional ZSCORE to ensure stable distribution for the portfolio harness
    return ZSCORE(smoothed_factor)