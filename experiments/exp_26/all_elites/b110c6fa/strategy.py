from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, TS_CORR, LOG, DECAYLINEAR, TS_SUM

def get_corwin_schultz(high, low, window=20):
    # Captures bid-ask spread proxy using high/low price ratios over a rolling window
    # High spreads indicate liquidity risk and potential reversal, low indicate stability
    log_hl = np.log(high / low)
    beta = (log_hl.rolling(2).mean() + log_hl.rolling(2).mean().shift(1)).pow(2)
    gamma = (np.log(high / low.shift(1))).pow(2)
    alpha = np.sqrt(2 * beta) - np.sqrt(beta)
    spread = (np.exp(alpha) - 1) / (np.exp(alpha) + 1)
    return spread.rolling(window).mean()

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primitives
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # 1. Residual Momentum: Use 250d window for regime-stable beta estimates
    beta = REGBETA(ret, mkt_ret, 250)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Liquidity Premium: Corwin-Schultz spread for microstructure insight
    liq_spread = get_corwin_schultz(h, l, 20)
    
    # 3. Microstructure Conviction: Volume-Price Correlation
    vp_corr = TS_CORR(ret, volume, 20)
    
    # 4. Volatility Scaling: Parkinson Volatility to normalize returns by risk
    log_range = np.log(h / (l + 1e-9))
    parkinson = (log_range**2).rolling(60).mean().pow(0.5)
    
    # 5. Composite signal: Combine residual returns, liquidity premium, and conviction
    # Use SIGN(vp_corr) to isolate momentum vs reversal regimes
    raw_signal = resid_ret * (1.0 - liq_spread) * np.sign(vp_corr) / (parkinson + 1e-9)
    
    # 6. Trend Decay: Prioritize recent price-volume shifts over older data
    decayed_signal = DECAYLINEAR(raw_signal, 30)
    
    # 7. Final Rank for cross-sectional stability
    return RANK(decayed_signal)