from __future__ import annotations
import pandas as pd
from helper import EMA, REGBETA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primary price fields
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # VWAP-to-Close ratio captures institutional execution pressure
    # Divergence indicates potential accumulation or distribution
    raw_signal = (vw / c) - 1.0
    
    # Amihud proxy: |ret| / ruble_volume, smoothed to define liquidity regime
    # We divide by turnover_value to penalize signals in illiquid, noisy regimes
    amihud = (ret.abs() / val.replace(0, 1e-6)).rolling(60).mean()
    liquidity_weight = 1.0 / (1.0 + amihud)
    
    # Scale signal by liquidity regime to prioritize high-conviction institutional moves
    scaled_signal = raw_signal * liquidity_weight
    
    # Estimate rolling beta to isolate idiosyncratic microstructure dynamics
    beta = REGBETA(ret, mkt, 250)
    residual_signal = scaled_signal - (beta.shift(1) * mkt)
    
    # Apply 60-bar DECAYLINEAR to enforce lower signal churn and improve persistence
    # This mitigates the high turnover penalty seen in short-window EMA signals
    final_signal = DECAYLINEAR(residual_signal, 60)
    
    # Return the final signal for ranking
    return final_signal