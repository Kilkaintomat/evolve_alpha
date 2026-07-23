from __future__ import annotations
import pandas as pd
from helper import TS_RANK, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Utilize adj_close to maintain consistent history across corporate actions
    price = panel['adj_close'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    # Calculate daily total returns
    returns = price.pct_change()
    # Use volume rank as a proxy for liquidity flow to filter momentum signals
    # 60-day window provides a stable basis for evaluating relative liquidity
    vol_rank = TS_RANK(volume, 60)
    # Compute liquidity-adjusted momentum; higher rank volume amplifies strong moves
    raw_signal = returns * vol_rank
    # Apply a 63-bar DECAYLINEAR window for signal smoothing to keep turnover low
    # 63 bars corresponds to one fiscal quarter, fitting the 'slow and smooth' requirement
    factor = DECAYLINEAR(raw_signal, 63)
    return factor