from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data to cross-sectional frames; adj_close for returns, high/low/value for microstructure
    adj_c = panel['adj_close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    
    # Daily returns for momentum signal
    ret = adj_c.pct_change(fill_method=None)
    
    # Corwin-Schultz spread proxy: variation in high/low as a liquidity measure
    # Dividing return by this proxy penalizes price moves driven by illiquidity spikes
    spread_proxy = (high / low - 1.0).rolling(20).mean()
    liq_adj_ret = ret / (spread_proxy + 1e-9)
    
    # Calculate conviction: ratio of current volume to 60-day median
    # This modulates the momentum signal by 'abnormal volume'
    med_vol = vol.rolling(60).median()
    conviction = vol / (med_vol + 1e-9)
    
    # Generate liquidity-conviction modulated momentum
    # Using EMA as a faster, weighted base for the trend component
    mom = EMA(liq_adj_ret, 20)
    signal = mom * conviction
    
    # Rank across cross-section to focus on relative performance
    ranked_signal = RANK(signal)
    
    # Decay smoothing to reduce turnover and align with informational persistence
    # 40-day horizon minimizes churn regularizer impact
    return DECAYLINEAR(ranked_signal, 40)