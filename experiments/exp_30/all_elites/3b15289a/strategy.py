from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, REGBETA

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
    
    # Beta-residualization to isolate idiosyncratic alpha
    # Using a standard 250-bar window to ensure beta is stable over long regimes
    beta = REGBETA(ret, mkt, 250)
    resi_ret = ret - beta.shift(1) * mkt
    
    # Microstructure components representing mean-reverting pressures
    # 1. Overnight gap reversal (sentiment correction)
    # 2. VWAP distance (execution pressure)
    overnight_ret = (o / SHIFT(adj_c, 1)) - 1
    intraday_pressure = (c / v) - 1
    
    # Raw alpha captures the idiosyncratic mean reversion
    raw_alpha = resi_ret - (0.5 * overnight_ret) - (0.5 * intraday_pressure)
    
    # Parkinson volatility for regime-based signal normalization
    # This helps dampen signal strength during high-volatility regimes
    parkinson_vol = (h / (l + 1e-6)).rolling(60).mean()
    
    # Liquidity filter: penalize signals where turnover/value is low (illiquid/noisy)
    liquidity_filter = (ret.abs() / (val.replace(0, 1e-6) + 1e-6))
    
    # Combine the base alpha with volatility and liquidity filters
    conditioned_alpha = raw_alpha / ((parkinson_vol + 1e-6) * (1 + liquidity_filter))
    
    # Apply a 45-bar DECAYLINEAR smoothing to reduce annual signal turnover
    # This balances execution latency against the need for stable, persistent ranking
    smoothed_alpha = DECAYLINEAR(conditioned_alpha, 45)
    
    # Cross-sectional normalization ensures the final ranking is robust across the universe
    return ZSCORE(smoothed_alpha)