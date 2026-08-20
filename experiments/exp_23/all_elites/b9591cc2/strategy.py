from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, TS_STD, DECAYLINEAR, RANK, ZSCORE, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core components
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    # Use Amihud proxy to penalize illiquid names that cause execution slippage
    # abs(ret)/value helps identify 'expensive' volume where returns are noisy relative to size
    illiquidity = (ret.abs() / (val + 1e-6))

    # VWAP Pressure: measures buyer exhaustion relative to volume-weighted cost
    # (vwap/open)-1 captures intraday decay/pressure better than close/vwap
    o = panel['open'].unstack('secid')
    vwap_pressure = (vwap / o) - 1.0
    
    # Liquidity Normalization: weight by turnover relative to 60-day mean
    adv60 = TS_MEAN(val, 60)
    rel_liq = val / (adv60 + 1e-9)
    
    # Combine pressure with liquidity intensity; ZSCORE at steps maintains scale
    # Intermediate ZSCORE prevents outliers from dominating the cross-sectional rank
    raw_signal = ZSCORE(vwap_pressure) * ZSCORE(rel_liq) * (1.0 / (ZSCORE(illiquidity) + 2.0))
    
    # Volatility Scaling: scale by TS_STD to suppress high-volatility regimes
    # We multiply by rel_liq to ensure we prioritize stable, liquid regimes
    vol_scale = 1.0 / (TS_STD(ret, 20) + 1e-9)
    
    # Smooth with DECAYLINEAR to ensure persistence, window reduced to 15 for responsiveness
    # This balances turnover costs (0.0025 * turnover) with short-term alpha decay
    smoothed = DECAYLINEAR(raw_signal * ZSCORE(vol_scale), 15)
    
    # Final ZSCORE ensures cross-sectional rank integrity across the 50-name pool
    return ZSCORE(smoothed)