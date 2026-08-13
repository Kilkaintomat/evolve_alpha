from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, TS_MEAN, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs: Prices for technicals, Volume/Value for Liquidity, USDRUB for macro regime
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Overnight gap component to capture structural overnight sentiment
    # Using rank to normalize the impact of extreme overnight moves
    gap = (o - c.shift(1)) / (c.shift(1) + 1e-9)
    gap_score = RANK(gap)

    # 2. Amihud-inspired illiquidity penalty
    # High Price Range / Value turnover indicates microstructure friction
    illiquidity = (h - l) / (val + 1e-9)
    liquidity_score = RANK(illiquidity)
    
    # 3. Price momentum conditioned on abnormal volume
    # Capture persistence while scaling by liquidity to avoid trapping the book
    adv60 = TS_MEAN(v, 60)
    abn_vol = v / (adv60 + 1e-9)
    price_mom = RANK(c / c.shift(20) - 1.0)
    signal = price_mom * RANK(abn_vol)
    
    # 4. Macro regime conditioning
    # Interact signal with USDRUB sensitivity to capture macro-beta exposure
    macro_sensitivity = TS_MEAN(CORR(ret, usdrub, 30), 20)
    
    # 5. Final alpha integration and turnover control
    # Combine gap_score with base signal, applying a 60-day decay to balance persistence and responsiveness
    # The liquidity_score acts as a dampener to avoid illiquid names
    raw_alpha = (signal + gap_score) * (1.0 - 0.3 * liquidity_score) * macro_sensitivity
    smoothed_alpha = DECAYLINEAR(raw_alpha, 60)
    
    # 6. Cross-sectional ranking for long-only book selection
    return RANK(smoothed_alpha)