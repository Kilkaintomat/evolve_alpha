from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, ZSCORE, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for daily processing
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # 1. Beta-residualized returns: using 120d window for better regime reactivity
    beta = REGBETA(ret, mkt_ret, 120)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Liquidity-Shock: Z-scored turnover to measure institutional flow conviction
    # Norm against 20d mean to catch recent anomalies
    turnover = vol / vol.rolling(60).mean().replace(0, np.nan)
    liq_shock = (turnover - turnover.rolling(20).mean()) / (turnover.rolling(20).std() + 1e-9)
    
    # 3. Short-term Reversal: 20-day rank to capture mean reversion
    reversal = -TS_RANK(ret, 20)
    
    # 4. Macro-regime gate: USDRUB trend adaptation
    # Dampen signals during high FX volatility to protect against regime regime-specific noise
    usr_trend = (usdrub / usdrub.shift(20)) - 1
    regime_gate = 1.0 / (1.0 + usr_trend.abs().rolling(60).mean())
    
    # 5. Integrate Mechanism: Combine components with ZSCORE to maintain stationarity
    # Weight factors to ensure balanced contribution from momentum and microstructure
    raw_signal = (0.5 * ZSCORE(resid_ret) + 
                  0.5 * ZSCORE(liq_shock) + 
                  1.0 * ZSCORE(reversal)) * regime_gate
    
    # 6. Smoothing: 60-day EMA to balance turnover and signal decay
    # Aligns with structural trends and reduces execution costs
    smoothed_signal = EMA(raw_signal, span=60)
    
    # Return RANK to ensure cross-sectional stationarity for B2 projection
    return RANK(smoothed_signal)