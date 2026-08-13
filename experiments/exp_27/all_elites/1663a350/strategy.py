from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core components for idiosyncratic and microstructure analysis
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Idiosyncratic Momentum: Calculate residual return using a 250-bar OLS beta
    # Beta shifted by 1 to prevent look-ahead bias in the market-neutral construction
    beta = REGBETA(ret, mkt_ret, 250)
    resid_ret = ret - (beta.shift(1) * mkt_ret)
    
    # Non-linear transformation to emphasize directional conviction over magnitude
    # Using signed square root to prevent excessive outlier influence
    directional_alpha = np.sign(resid_ret) * np.sqrt(np.abs(resid_ret))

    # 2. Microstructure Alpha: VWAP pressure as mean-reversion proxy
    # Captures intraday divergence, a structural inefficiency in MOEX liquidity
    vwap_pressure = (close / vwap) - 1
    
    # 3. Liquidity weighting: capture sudden shocks via 20-bar relative turnover
    # This filters for high-conviction liquidity days versus stale, low-volatility days
    med_turnover = turnover.rolling(20).median()
    rel_vol = turnover / (med_turnover + 1e-9)

    # Combine the mechanisms: align idiosyncratic alpha with microstructure pressure
    # Interaction weighted by relative volume to focus on high-conviction participation
    raw_signal = directional_alpha * vwap_pressure * rel_vol
    
    # 4. Temporal decay: Reduce smoothing window to 30 bars to improve responsiveness
    # This mitigates the excessive lag of the previous 63-bar smoothing
    smoothed = DECAYLINEAR(raw_signal, 30)
    
    # 5. Final cross-sectional rank normalization
    # Produces a stable cross-sectional order for the beta-neutral book projection
    return ZSCORE(RANK(smoothed))