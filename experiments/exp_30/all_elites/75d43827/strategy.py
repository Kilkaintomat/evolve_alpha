from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, REGBETA, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data into wide panels for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # Beta-residualization to isolate idiosyncratic alpha using stable 250-bar window
    beta = REGBETA(ret, mkt, 250)
    resi_ret = ret - beta.shift(1) * mkt
    
    # Microstructure components for mean-reverting alpha
    # Overnight gap reversal targets sentiment overreaction
    overnight_ret = (o / SHIFT(adj_c, 1)) - 1
    # VWAP pressure: capture institutional execution bias independent of price scaling
    vwap_pressure = (c - v) / v
    
    # Base alpha captures idiosyncratic mean reversion
    raw_alpha = resi_ret - (0.5 * overnight_ret) - (0.5 * vwap_pressure)
    
    # Parkinson volatility: capture price instability
    parkinson_vol = (h / (l + 1e-6)).rolling(60).mean()
    # Vol-adaptive scaling: dampens alpha in high-volatility regimes (TS_RANK based)
    vol_scaler = 1 / (1 + TS_RANK(parkinson_vol, 60))
    
    # Liquidity filter: penalize signals where turnover/value is low (illiquid/noisy)
    liquidity_filter = (ret.abs() / (val.replace(0, 1e-6) + 1e-6))
    
    # Apply scaling to focus on low-volatility, higher-liquidity regimes
    conditioned_alpha = raw_alpha * vol_scaler / (1 + liquidity_filter)
    
    # Apply 25-bar DECAYLINEAR smoothing to improve signal agility and reduce turnover lag
    smoothed_alpha = DECAYLINEAR(conditioned_alpha, 25)
    
    # Cross-sectional normalization for robust final ranking
    return ZSCORE(smoothed_alpha)