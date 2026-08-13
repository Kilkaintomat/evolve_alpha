from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, TS_MEAN, CORR, TS_MAX, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Microstructure Risk: Relative Amihud illiquidity (abs return per ruble volume)
    # Captures microstructure friction; more stable than volatility/value products
    amihud = (ret.abs() / (val + 1e-6)).rolling(60).mean()
    rel_amihud = amihud / TS_MEAN(amihud, 252)
    liquidity_score = 1.0 / (rel_amihud + 1e-9)
    
    # 2. Price momentum conditioned on abnormal volume
    # Capture persistence while scaling by liquidity to avoid trapping the book
    adv60 = TS_MEAN(v, 60)
    abn_vol = v / (adv60 + 1e-9)
    price_mom = RANK(c / c.shift(20) - 1.0)
    signal = price_mom * RANK(abn_vol)
    
    # 3. Macro regime conditioning
    # Capture sensitivity to currency regime risks
    macro_sensitivity = TS_MEAN(CORR(ret, usdrub, 30), 20)
    
    # 4. Long-term structural anchor
    # Provides a slow-moving regime bias relative to local peaks
    structural_anchor = 1.0 + (c / TS_MAX(c, 252) - 1.0)
    
    # 5. Final alpha integration and turnover control
    # Combine all logic with 180-day decay for stable, slow ranking
    raw_alpha = signal * liquidity_score * macro_sensitivity * structural_anchor
    smoothed_alpha = DECAYLINEAR(raw_alpha, 180)
    
    # 6. Final output as cross-sectional rank
    return RANK(smoothed_alpha)