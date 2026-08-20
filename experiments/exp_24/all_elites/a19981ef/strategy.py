from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, REGBETA, SHIFT
from seed_pools.ops import INDNEUTRALIZE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract data
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    sector = panel['sector'].unstack('secid')

    # VWAP divergence signal: captures intraday pressure (5-period mean as in parent)
    pressure = ((c - vwap) / (c + 1e-9)).rolling(5).mean()
    
    # Overnight gap signal: captures information diffusion overnight
    gap = (o / SHIFT(c, 1)) - 1
    
    # Combine microstructure and overnight anomaly
    # Combine with equal weighting initially; normalization occurs via Ranking
    combined_signal = pressure + gap

    # Sector neutralization to remove industry-wide trends
    neut_signal = INDNEUTRALIZE(combined_signal, sector)

    # Increase smoothing to 90 days to suppress turnover
    # Higher decay window forces stability and lowers turnover penalty
    decayed_signal = DECAYLINEAR(neut_signal, 90)

    # Beta-neutralization with faster 60-day adaptive window
    # Allows cleaner isolation of alpha in a dynamic market environment
    beta = REGBETA(ret, mkt_ret, 60)
    beta_neutral_signal = decayed_signal - (beta * mkt_ret)

    # Final cross-sectional ranking
    return RANK(beta_neutral_signal)