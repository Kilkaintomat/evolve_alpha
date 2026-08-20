from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, TS_STD, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # 1. Microstructure: VWAP divergence weighted by turnover to isolate institutional conviction
    # Divergence from VWAP is a classic mean-reversion proxy
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    
    # 2. Amihud Illiquidity: Measure of market impact cost (abs_ret / value_turnover)
    # Lower Amihud denotes higher liquidity; we rank this to prioritize tradeable, stable names
    amihud = (ret.abs()) / (val + 1e-6)
    liq_rank = RANK(amihud)
    
    # 3. Residual Momentum: Isolate idiosyncratic skill using 60-day beta
    # Decay-smoothed to reduce sensitivity to spurious daily returns
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 45)
    
    # 4. Volatility-of-Volatility: Dynamic scaling to identify trend-breaking regimes
    # We use the volatility of the residual return to dampen signals in unstable regimes
    vol_of_vol = TS_STD(resid_ret, 20)
    vol_damp = 1.0 / (vol_of_vol + 1e-6)
    
    # 5. Integrate signals: Combine mean-reversion, momentum, and liquidity
    # Balancing momentum persistence with institutional mean-reversion
    raw_signal = (momentum - 0.5 * vwap_div) * vol_damp
    
    # 6. Apply liquidity-based coverage constraint
    # Relaxing the filter to 0.3 quantile to broaden the universe while keeping liquid names
    liq_mask = (turnover > turnover.rolling(60).quantile(0.3)).astype(float)
    final_signal = raw_signal * liq_rank * liq_mask
    
    # 7. Final cross-sectional ranking
    # Using ZSCORE for better spread across the 50-name cross-section
    return ZSCORE(final_signal)