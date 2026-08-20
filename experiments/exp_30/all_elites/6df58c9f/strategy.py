from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    op = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # Calculate raw returns including the overnight gap
    # This captures full institutional information diffusion
    ret = (adj_c / SHIFT(adj_c, 1)) - 1
    
    # Beta-residualization: isolate stock-specific alpha
    # 250-bar window for stable beta estimation
    beta = REGBETA(ret, mkt_ret, 250)
    beta_neutral_ret = ret - beta.shift(1) * mkt_ret

    # Volume-weighted idiosyncratic signal to ensure liquidity-adjusted entries
    # We normalize by total volume to reduce sensitivity to extreme low-volume trades
    vwma_signal = (beta_neutral_ret * val).rolling(20).sum() / (val.rolling(20).sum() + 1e-9)

    # ZSCORE normalization stabilizes cross-sectional signal strength
    # This mitigates the impact of extreme outliers
    norm_signal = ZSCORE(vwma_signal)

    # Apply DECAYLINEAR(60) to balance signal responsiveness with turnover control
    # 60-bar window matches typical MOEX regime persistence
    smoothed_signal = DECAYLINEAR(norm_signal, 60)

    # Return ZSCORE to ensure robust cross-sectional ordering for the long-only book
    return ZSCORE(smoothed_signal)