from __future__ import annotations
import pandas as pd
from helper import SCALE, ZSCORE, DECAYLINEAR, REGBETA, SIGN, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs: price, vwap, market returns, and macro FX trends
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    fx_ret = panel['usdrub'].unstack('secid')
    
    # 1. Microstructure Alpha: VWAP deviation smoothed over 60 days
    # Using a 60-day DECAYLINEAR significantly reduces turnover versus 20-day horizons.
    vwap_dev = DECAYLINEAR(c / vw - 1, 60)
    
    # 2. Residualization: Remove market beta exposure (250-bar estimation)
    # Isolates stock-specific performance to ensure beta-neutral book success.
    beta = REGBETA(panel['ret'].unstack('secid'), mkt_ret, 250).shift(1)
    residual_alpha = vwap_dev - beta * mkt_ret
    
    # 3. Macro Regime Filter: Use sign filter instead of raw trend magnitude
    # This forces the signal to switch orientation only on clear FX momentum shifts.
    fx_regime = SIGN(DECAYLINEAR(fx_ret, 60))
    regime_alpha = residual_alpha * fx_regime
    
    # 4. Final Smoothing: 5-bar EMA to improve stability of final ranks
    # This prevents day-to-day oscillations which reduce Net PnL.
    smoothed_alpha = EMA(regime_alpha, 5)
    
    # 5. Normalization: SCALE/ZSCORE ensures consistent cross-sectional ranking
    # This maps the residualized/macro-filtered signal into a tradeable factor matrix.
    return SCALE(ZSCORE(smoothed_alpha))