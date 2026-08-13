from __future__ import annotations
import pandas as pd
from helper import TS_CORR, LOG, DELTA, RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary features to wide frames
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    to = panel['turnover'].unstack('secid')
    prev_c = c.shift(1)
    # Compute log volume change to normalize volume spikes
    vol_delta = DELTA(LOG(v), 5)
    # Compute intraday gap return: (open - previous_close) / previous_close
    gap_ret = (o - prev_c) / prev_c
    # Calculate short-term correlation between volume flow and price gaps
    # This captures the price-volume interplay mechanism
    interaction = TS_CORR(RANK(vol_delta), RANK(gap_ret), 20)
    # Aggregate signal normalized by cross-sectional ZSCORE to ensure stable ranking
    # Multiplying by turnover provides a liquidity-based bias to reduce cost drag
    factor = ZSCORE(interaction) * to.clip(upper=0.05)
    return factor