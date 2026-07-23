from __future__ import annotations
import pandas as pd
from helper import REGBETA, EMA, TS_STD, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data to wide format for cross-sectional operations.
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # Isolate idiosyncratic return by residualizing vs IMOEX using 63-bar beta.
    # This ensures the factor is market-neutral and non-correlated with beta-momentum.
    beta = REGBETA(ret, mkt_ret, 63)
    resid_ret = ret - beta.shift(1) * mkt_ret

    # Calculate liquidity pressure as relative volume surge (current vs 45-day trend).
    # This filters for idiosyncratic trends that are supported by high investor interest.
    vol_ma = EMA(vol, 45)
    liq_pressure = vol / (vol_ma + 1e-12)

    # Compute raw intensity: idiosyncratic return scaled by liquidity pressure.
    # Multiplying ensures that only significant price moves supported by volume are captured.
    raw_intensity = resid_ret * liq_pressure

    # Normalize by local volatility to ensure signal stability across regimes.
    # This penalizes high-variance assets that contribute to drawdowns.
    vol_norm = raw_intensity / (TS_STD(raw_intensity, 45) + 1e-12)

    # Return a 45-bar EMA smoothed signal to maintain low turnover.
    # The window choice balances responsiveness (recency) and signal decay (stability).
    return EMA(vol_norm, 45)