from __future__ import annotations
import pandas as pd
from helper import IMAX, IMIN, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and volume data from panel
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # Calculate Aroon-like volatility range indicator (30-day window)
    range_osc = (IMAX(h, 30) - IMIN(lo, 30)) / 30

    # Calculate liquidity proxy (Amihud-like ratio: abs(return)/value). 
    # Here we use value/volume as a proxy for price-impact-adjusted liquidity.
    # Using a 10-day median to ensure stability.
    liq_proxy = (val / (vol + 1e-9)).rolling(10).median()

    # Combine the range oscillator with liquidity scaling to reduce noise in illiquid names.
    # We utilize log to handle skew in the liquidity ratio.
    combined_factor = range_osc * (1.0 / (1.0 + liq_proxy))

    # Apply EMA smoothing to reduce signal turnover (halflife 5 bars).
    # This mitigates the impact of high-churn rankings identified in insights.
    return EMA(combined_factor, 5)