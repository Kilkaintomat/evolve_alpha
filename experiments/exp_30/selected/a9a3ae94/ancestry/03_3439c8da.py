from __future__ import annotations
import pandas as pd
from helper import EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primary price fields and market data
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    # Calculate VWAP-to-Close ratio as a microstructure proxy for liquidity pressure
    # Divergence indicates potential institutional accumulation or distribution
    raw_signal = (vw / c) - 1.0
    # Estimate rolling beta to neutralize market sensitivity (250-bar window)
    beta = REGBETA(ret, mkt, 250)
    # Residualize the signal: remove the exposure to the market factor (beta * market return)
    # This helps isolate stock-specific microstructure dynamics
    residual_signal = raw_signal - (beta.shift(1) * mkt)
    # Apply EMA smoothing to reduce daily churn and improve signal persistence
    # Window of 20 bars balances responsiveness with turnover reduction
    smoothed_signal = EMA(residual_signal, 20)
    return smoothed_signal