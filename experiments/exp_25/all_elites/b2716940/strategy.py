from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, TS_MEAN, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core pricing and volume metrics
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['turnover'].unstack('secid')
    ruonia = panel['ruonia'].unstack('secid')
    
    # 1. Microstructure: Institutional divergence (VWAP vs Close)
    # Captures execution-driven pressure as deviation from daily volume-weighted average
    vwap_div = (vwap / close) - 1.0
    
    # 2. Liquidity Filter: Relative turnover normalized over 60 days
    # Identifies stocks with abnormal volume relative to their own history
    adv60 = TS_MEAN(volume, 60)
    rel_vol = volume / (adv60 + 1e-9)
    
    # 3. Macro Regime Filter: RUONIA trend as a regime-switch bias
    # Scales factor exposure to adapt to changing interest rate environments
    ruonia_ma = EMA(ruonia, 60)
    regime_bias = np.sign(ruonia - ruonia_ma)
    
    # 4. Multiplicative alpha construction
    # Combines volume-weighted pressure with regime bias for robust signal selection
    # Use ZSCORE to normalize cross-sectionally before interaction
    alpha = ZSCORE(vwap_div) * rel_vol * (regime_bias + 1.0)
    
    # 5. Smoothing: Moderate EMA to ensure signal persistence without excessive lag
    # 40-bar smoothing balances RankIC decay with the turnover penalty (signal_turnover_ann < 10)
    smoothed_alpha = EMA(alpha, 40)
    
    # Return the cross-sectional rank for the long-only book
    return RANK(smoothed_alpha)