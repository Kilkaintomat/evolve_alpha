from __future__ import annotations
import pandas as pd
from helper import TS_CORR, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and exogenous macro data (Brent)
    ret = panel["ret"].unstack("secid")
    brent = panel["brent"].unstack("secid")
    # Use turnover as a proxy for liquidity
    turnover = panel["turnover"].unstack("secid")
    # 60-bar window provides a more stable horizon than the previous 9-20 bar windows
    window = 60
    # Compute correlation between stock returns and oil price changes as a macro-tilt factor
    # This captures structural exposure to energy sector dynamics, which is persistent
    macro_tilt = TS_CORR(ret, brent, window)
    # Adjust the macro tilt by liquidity to prioritize more stable/tradable assets
    # We use turnover to penalize illiquid regimes where correlation might be noisy
    liquidity_adj = macro_tilt * TS_MEAN(turnover, window)
    # Return the ZSCORE of the factor for continuous cross-sectional ranking
    # ZSCORE improves the signal granularity compared to binary 0/1 splits
    return ZSCORE(liquidity_adj)