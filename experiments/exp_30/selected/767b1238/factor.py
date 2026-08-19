from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    op = panel['open'].unstack('secid')
    hi = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # Beta-residualization: compute trailing 250-bar beta for idiosyncratic focus
    ret = adj_c / SHIFT(adj_c, 1) - 1
    beta = REGBETA(ret, mkt_ret, 250)
    beta_neutral_ret = ret - beta.shift(1) * mkt_ret
    
    # Overnight gap reversal: structural MOEX signal
    # Normalizing by volatility (range) to reduce noise impact
    range_vol = (hi - lo).rolling(60).mean()
    overnight_gap = (op / SHIFT(c, 1)) - 1
    normalized_gap = overnight_gap / (range_vol.replace(0, 1e-6))
    
    # Liquidity exhaustion: abnormal turnover detects institutional flow changes
    avg_turnover = TS_MEAN(turnover, 60)
    liquidity_factor = turnover / (avg_turnover + 1e-9)
    
    # Combine idiosyncratic reversal with structural gap and liquidity filters
    # The reversal component is stabilized by a deep memory window
    reversal_component = beta_neutral_ret.rolling(60).min()
    raw_signal = (reversal_component - normalized_gap) * liquidity_factor
    
    # Apply DECAYLINEAR (250) to force long-term persistence and minimize churn
    # This addresses the high turnover penalty observed in the parent
    smoothed_signal = DECAYLINEAR(raw_signal, 250)
    
    # Final cross-sectional ranking ensures stability for the long-only book
    return ZSCORE(smoothed_signal)