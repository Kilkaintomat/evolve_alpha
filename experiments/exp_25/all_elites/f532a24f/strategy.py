from __future__ import annotations
import pandas as pd
from helper import RANK, SHIFT, TS_CORR, EMA, ZSCORE, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Raw input extraction using adjusted data to account for corporate actions
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # Beta calculation with a faster 60-day window to reflect current sensitivities
    beta = REGBETA(ret, mkt_ret, 60)
    
    # Mechanism 1: Lead-lag alpha, residualized to isolate idiosyncratic motion
    # Short 20-day window to capture high-frequency microstructure info
    lead_lag = TS_CORR(SHIFT(o - c, 1), c, 20)
    resid_lead_lag = lead_lag - (beta * mkt_ret.reindex(lead_lag.index, method='ffill'))
    
    # Mechanism 2: VWAP-to-Price pressure alpha, residualized
    # Measures tactical price pressure relative to typical execution volume
    vwap_alpha = c / (v + 1e-9) - 1
    resid_vwap = vwap_alpha - (beta * mkt_ret.reindex(vwap_alpha.index, method='ffill'))
    
    # Mechanism 3: Liquidity quality filtering using turnover ratio
    # We cross-sectionally weight factors by liquidity to prioritize high-capacity names
    liq_w = RANK(EMA(turnover, 20))
    
    # Combined signal ranking with heavy smoothing via EMA(60)
    # EMA(60) reduces turnover significantly to meet the <10 annual turnover target
    raw_signal = (RANK(resid_lead_lag) + RANK(resid_vwap)) * liq_w
    final_signal = EMA(raw_signal, 60)
    
    # Return standardized cross-sectional ranking
    return ZSCORE(final_signal)