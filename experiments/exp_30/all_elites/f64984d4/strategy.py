from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide panels for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    lo = panel['low'].unstack('secid')
    hi = panel['high'].unstack('secid')
    op = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate intraday volume exhaustion: last bar volume vs 20-bar rolling mean
    # High volume exhaustion suggests potential reversal in trend
    vol_exhaustion = vol / vol.rolling(20).mean()
    
    # Parkinson volatility (20-bar) normalized cross-sectionally
    # Cross-sectional ZSCORE prevents high-vol names from dominating the signal
    parkinson_vol = ZSCORE((hi / (lo + 1e-9)).rolling(20).mean())
    
    # Compute trailing 250-bar beta for residual returns
    ret = adj_c / SHIFT(adj_c, 1) - 1
    beta = REGBETA(ret, mkt_ret, 250)
    beta_neutral_ret = ret - beta.shift(1) * mkt_ret
    
    # Microstructure signal: overnight gap reversal
    overnight_gap = (op / SHIFT(c, 1)) - 1
    
    # Raw alpha combining idiosyncratic momentum, reversal, and liquidity exhaustion
    # Normalization by ZSCORE-scaled vol ensures robustness
    raw_signal = (ZSCORE(-beta_neutral_ret) - ZSCORE(overnight_gap) + ZSCORE(vol_exhaustion)) / (parkinson_vol + 1.0)
    
    # Apply DECAYLINEAR to enforce persistent alpha capture
    # Window reduced to 40 to significantly improve responsiveness to regimes
    smoothed_signal = DECAYLINEAR(raw_signal, 40)
    
    # Final cross-sectional ZSCORE to ensure robust ranking
    return ZSCORE(smoothed_signal)