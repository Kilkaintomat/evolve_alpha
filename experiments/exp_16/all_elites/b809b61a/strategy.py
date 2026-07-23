from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, EMA, RANK, TS_RANK, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data to wide format for cross-sectional operations.
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # Isolate idiosyncratic return by residualizing vs IMOEX using 21-bar beta.
    # Using a shorter 21-bar window to better adapt to shifting market beta regimes.
    beta = REGBETA(ret, mkt_ret, 21)
    resid_ret = ret - beta.shift(1) * mkt_ret

    # Use relative volume rank over 63 days as a liquidity pressure metric.
    # RANK ensures bounded inputs [0,1] to reduce impact of volume outliers.
    liq_pressure = TS_RANK(vol, 63)

    # Intraday momentum exhaustion: close vs VWAP difference.
    # Identifies potential mean-reversion if price deviates from volume-weighted execution.
    intra_press = 1.0 - (close / (vwap + 1e-12))

    # Combine idiosyncratic return, liquidity pressure, and intraday price pressure.
    # Additive composite avoids the instability of direct multiplicative scaling.
    raw_intensity = resid_ret + 0.5 * liq_pressure + 0.5 * intra_press

    # Cross-sectional rank normalization ensures consistent ranking behavior.
    # This stabilizes the book construction relative to TS_STD which is sensitive to outliers.
    rank_signal = RANK(raw_intensity)

    # Apply 120-bar EMA to maintain long-term signal persistence.
    # This directly addresses the high turnover observed in previous iterations.
    return EMA(rank_signal, 120)