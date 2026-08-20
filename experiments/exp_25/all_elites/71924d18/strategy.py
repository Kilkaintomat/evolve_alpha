from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, CORR, TS_MEAN, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price and liquidity data
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Short-term drift: 5-day return to capture momentum/reversal transition
    drift = (c / SHIFT(c, 5)) - 1.0
    
    # 2. Institutional Friction: Price vs VWAP divergence
    # High divergence suggests institutional pressure or liquidity exhaustion
    friction = (c / (vw + 1e-9)) - 1.0
    
    # 3. Liquidity conditioning: abnormal volume to weight the pressure
    adv60 = TS_MEAN(vol, 60)
    abn_vol = vol / (adv60 + 1e-9)
    
    # 4. Integrated Signal: Drift tempered by liquidity-scaled friction
    # Rank-based combination preserves stability across volatility regimes
    raw_alpha = RANK(drift) - RANK(friction * abn_vol)
    
    # 5. Macro Regime Filter: Adjust factor sensitivity based on FX trend
    # Captures regime-based risk premiums tied to Currency/Equity correlation
    fx_trend = EMA(usdrub, 20) - EMA(usdrub, 60)
    fx_sign = np.sign(fx_trend)
    alpha_macro = raw_alpha * fx_sign
    
    # 6. Final Ranking: Cross-sectional rank keeps the book construction stable
    # The regularizer penalizes high turnover; ranking keeps it within bounds
    return RANK(alpha_macro)