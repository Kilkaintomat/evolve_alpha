from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, REGBETA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data to wide frames
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Isolate idiosyncratic alpha via beta-residual
    # 250 bars is the stable standard for beta estimation
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - beta.shift(1) * mkt_ret
    
    # Parkinson volatility for noise conditioning
    # Range captures intraday volatility better than raw returns
    parkinson_vol = (h / l).apply(lambda x: x.rolling(10).mean())
    
    # Liquidity tilt using volume/ADV to prioritize liquid names
    adv = v.rolling(20).median()
    liquidity_tilt = v / (adv + 1e-9)
    
    # Momentum component: 10-bar smoothed residual return
    # Momentum is conditioned by liquidity
    momentum = EMA(res_ret, 10) * liquidity_tilt
    
    # Overnight gap reversal: microstructure mean-reversion
    overnight_gap = (o / SHIFT(c, 1)) - 1
    
    # Combine mechanisms: alpha = momentum - gap
    # Condition by inverse Parkinson volatility to dampen noise
    raw_alpha = (momentum - overnight_gap) / (parkinson_vol + 1e-9)
    
    # Faster smoothing (DECAYLINEAR 10) to improve recency/agility
    smoothed_alpha = DECAYLINEAR(raw_alpha, 10)
    
    # Cross-sectional ZSCORE to ensure stable ranking
    return ZSCORE(smoothed_alpha)