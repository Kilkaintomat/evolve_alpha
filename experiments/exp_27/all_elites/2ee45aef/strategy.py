from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract close prices and macro exogenous context
    close = panel['close'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Macro trend: Measure the recent momentum of the USD/RUB rate.
    # This acts as a regime indicator for the cross-section.
    rub_trend = (usdrub / usdrub.shift(20)) - 1
    
    # 2. Price momentum: Short-term return momentum relative to market-context.
    # Using a 10-bar window to capture faster microstructure mean-reversion.
    ret = (close / close.shift(1)) - 1
    price_mom = (close / close.shift(10)) - 1
    
    # 3. Macro interaction: Modulate the stock signal by the ruble trend.
    # This forces the factor to tilt toward stocks that respond to FX regimes.
    # Adding a small constant to ensure sign stability in the interaction.
    raw_signal = price_mom * rub_trend
    
    # 4. Smoothing: Use DECAYLINEAR to maintain rank stability and reduce turnover.
    # The previous 99.8 turnover suggests we need a persistent signal.
    smoothed_signal = DECAYLINEAR(raw_signal, 40)
    
    # 5. Normalization: Rank-based ZSCORE ensures we focus on relative performance
    # and stabilizes the cross-section for the beta-neutral projection.
    return ZSCORE(RANK(smoothed_signal))