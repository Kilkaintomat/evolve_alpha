from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, LOG, RANK, TS_RANK, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector operations across secid
    close = panel['close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    close_lag = close.shift(1)
    
    # 1. Overnight Gap Factor: captures non-trading hour momentum
    # Volatility and volume adjusted to ensure informative imbalance
    overnight_gap = LOG(open_px / close_lag.replace(0, np.nan))
    rel_vol = vol / vol.rolling(60).mean().replace(0, np.nan)
    gap_signal = EMA(overnight_gap * rel_vol, 40) 
    
    # 2. Liquidity shock measure: turnover deviation normalized by market context
    # Standardizing helps identify abnormal volume spikes vs regime mean
    avg_turnover = vol.rolling(60).mean()
    liquidity_shock = (vol - avg_turnover) / (vol.rolling(60).std() + 1e-9)
    
    # 3. Short-term Reversal: 20-day rank, reduced weight to allow diversification
    reversal = -TS_RANK(ret, 20)
    
    # 4. Macro Regime Gate: Scale signal by FX trend to filter systemic noise
    # USDRUB trend (20-day) acts as a dampener during high volatility
    fx_trend = (usdrub / usdrub.shift(20)) - 1.0
    regime_gate = 1.0 / (1.0 + fx_trend.abs().rolling(60).mean())

    # 5. Composite Signal Construction: Balancing components
    # Reduced reversal weight and added regime scaling to improve stability
    comp = (ZSCORE(gap_signal) 
            + 0.5 * ZSCORE(liquidity_shock)
            + 0.5 * ZSCORE(reversal)) * regime_gate
    
    # 6. Final Smoothing: 60 bars using DECAYLINEAR for better recency-adjusted IC
    # Increased window to 60 to drastically reduce transaction turnover
    smoothed_signal = DECAYLINEAR(comp, 60)
    
    return RANK(smoothed_signal)