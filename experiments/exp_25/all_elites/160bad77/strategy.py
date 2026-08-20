from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, TS_MEAN, CORR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs: Prices for technicals, Volume/Value for Liquidity, USDRUB for macro regime
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Amihud-inspired illiquidity penalty
    # High Price Range / Value turnover indicates microstructure friction
    illiquidity = (h - l) / (val + 1e-9)
    liquidity_score = RANK(illiquidity)
    
    # 2. Price momentum conditioned on abnormal volume
    # Capture persistence while scaling by liquidity to avoid trapping the book
    adv60 = TS_MEAN(v, 60)
    abn_vol = v / (adv60 + 1e-9)
    price_mom = RANK(c / c.shift(20) - 1.0)
    signal = price_mom * RANK(abn_vol)
    
    # 3. Macro regime conditioning
    # Interact signal with USDRUB sensitivity to capture macro-beta
    macro_sensitivity = TS_MEAN(CORR(ret, usdrub, 30), 20)
    
    # 4. Final alpha integration and turnover control
    # Apply 120-day decay to enforce persistence (low churn)
    raw_alpha = signal * (1.0 - 0.5 * liquidity_score) * macro_sensitivity
    smoothed_alpha = DECAYLINEAR(raw_alpha, 120)
    
    # 5. Cross-sectional ranking for long-only book selection
    return RANK(smoothed_alpha)