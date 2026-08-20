from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, ZSCORE, EMA, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Overnight microstructure mean-reversion
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = RANK(overnight_ret - intraday_ret)

    # 2. Volume-Price Divergence: Capture liquidity pressure via deviation from VWAP
    # This signals mean reversion when price deviates significantly from average traded cost
    vwap_divergence = (close - vwap) / (vwap + 1e-9)

    # 3. Amihud Illiquidity proxy: Capture liquidity risk premiums
    # Higher values indicate higher cost-to-trade, often associated with reversal potential
    amihud = (ret.abs() / (val + 1e-9)).rolling(20).mean()
    
    # 4. Parkinson Regime gate: Use sigmoid to filter high-volatility regimes dynamically
    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    vol_proxy = EMA(parkinson**2, 60)
    regime_gate = 1.0 / (1.0 + np.exp(10.0 * (vol_proxy / vol_proxy.rolling(252).mean() - 1.0)))

    # 5. Combined Signal: Interaction of gap behavior, VWAP divergence, and liquidity
    # We subtract Amihud to avoid buying into illiquid, risky names
    raw_signal = (0.4 * gap_alpha) - (0.3 * RANK(vwap_divergence)) - (0.3 * RANK(amihud))

    # 6. Final smoothing: 20-bar DECAYLINEAR to improve responsiveness to recent data
    # This balances turnover reduction with the need to capture fresh alpha
    return RANK(DECAYLINEAR(raw_signal * regime_gate, 20))