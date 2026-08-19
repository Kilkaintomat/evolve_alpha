from __future__ import annotations
import pandas as pd
from helper import ZSCORE, REGBETA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel dimensions for wide format calculations
    c = panel["close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    ret = panel["ret"].unstack("secid")

    # Liquidity-driven price pressure: how far is the close from the daily volume-weighted average?
    # This captures short-term microstructure pressure (reversal anomaly).
    # We use a slight decay to reduce noise and lower the turnover penalty.
    pressure = DECAYLINEAR(c / vwap - 1.0, 10)

    # Beta-neutralize the factor to isolate idiosyncratic price dynamics from index moves.
    # Estimate beta over a 250-bar rolling window to ensure regime relevance.
    beta = REGBETA(ret, mkt_ret, 250)
    factor = pressure - beta.shift(1) * mkt_ret

    # Z-score cross-sectionally every bar to ensure a balanced long-only exposure
    # and improve the RankIC by standardizing the factor distribution.
    return ZSCORE(factor)