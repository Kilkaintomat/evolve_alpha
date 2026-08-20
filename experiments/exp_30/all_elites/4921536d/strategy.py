from __future__ import annotations
import pandas as pd
from helper import REGBETA, DECAYLINEAR, RANK, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data into (begin x secid) frames for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # Beta-neutralization: Remove market beta to focus on idiosyncratic signals
    beta = REGBETA(ret, mkt, 250)
    resi_ret = ret - beta.shift(1) * mkt
    
    # Amihud Illiquidity proxy: |residual_ret| / ruble_turnover
    # Measures cost of liquidity provision; higher values signify risk premia
    amihud = resi_ret.abs() / (val.replace(0, 1e-6) + 1e-3)
    
    # Parkinson Range Volatility: (log(high/low))^2
    # Captures intraday volatility peaks without requiring high-frequency data
    parkinson = LOG(high / low) ** 2
    
    # Combined Liquidity-Risk Factor:
    # We look for high-illiquidity, high-volatility stocks that have underperformed (reversal)
    # The interaction captures the risk-premia of illiquid assets during volatile periods
    combined_signal = -(amihud + parkinson)
    
    # Smoothing: Use DECAYLINEAR to enforce persistence and lower turnover
    # 60-bar window provides stability while maintaining responsiveness
    smoothed = DECAYLINEAR(combined_signal, 60)
    
    # Output cross-sectional ranking to define the long-only book
    # This forces the model to select the best relative performers while ignoring scale
    return RANK(smoothed)