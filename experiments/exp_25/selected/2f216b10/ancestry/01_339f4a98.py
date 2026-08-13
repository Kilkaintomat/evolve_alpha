from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, TS_MEAN, CORR, TS_MAX, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Structural Liquidity/Volatility Interaction
    # Replaced aggressive liquidity penalty with a normalized volume-volatility measure
    # This captures microstructure efficiency without suppressing active, liquid stocks
    liquidity_vol_score = 1.0 / (TS_STD(ret, 20) * (val + 1e-9))
    
    # 2. Price momentum conditioned on abnormal volume
    # Capture persistence while scaling by liquidity to avoid trapping the book
    adv60 = TS_MEAN(v, 60)
    abn_vol = v / (adv60 + 1e-9)
    price_mom = RANK(c / c.shift(20) - 1.0)
    signal = price_mom * RANK(abn_vol)
    
    # 3. Macro regime conditioning
    # Retained USDRUB sensitivity as it captures significant MOEX systemic risk
    macro_sensitivity = TS_MEAN(CORR(ret, usdrub, 30), 20)
    
    # 4. Long-term structural anchor
    # Added price-to-max ratio to provide a slow-moving regime bias
    structural_anchor = 1.0 + (c / TS_MAX(c, 252) - 1.0)
    
    # 5. Final alpha integration and turnover control
    # Combine all logic with 120-day decay for stable ranking
    raw_alpha = signal * liquidity_vol_score * macro_sensitivity * structural_anchor
    smoothed_alpha = DECAYLINEAR(raw_alpha, 120)
    
    # 6. Final output as rank
    return RANK(smoothed_alpha)