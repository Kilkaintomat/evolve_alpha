from __future__ import annotations
import pandas as pd
from helper import REGBETA, DECAYLINEAR, RANK, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # Isolate idiosyncratic return (beta-neutral) using 63 bars
    beta = REGBETA(ret, mkt_ret, 63)
    resid_ret = ret - beta.shift(1) * mkt_ret

    # Define liquidity-driven conviction using relative turnover surges.
    # Using rank-based turnover intensity ensures robustness against absolute volume shifts.
    liq_surge = RANK(turnover / (EMA(turnover, 63) + 1e-12))

    # Capture price-liquidity interplay via VWAP-displacement, indicating pressure.
    # (close/vwap - 1) captures the price relative to the daily execution average.
    price_pressure = (close / (vwap + 1e-12)) - 1.0

    # Combine idiosyncratic return with liquidity-conviction and pressure.
    # Product provides a directional intensity measure for cross-sectional ranking.
    raw_factor = resid_ret * liq_surge * price_pressure

    # Smooth the factor trajectory using DECAYLINEAR (60 bars).
    # This balances recent signal relevance with the stability required for low turnover.
    return DECAYLINEAR(raw_factor, 60)