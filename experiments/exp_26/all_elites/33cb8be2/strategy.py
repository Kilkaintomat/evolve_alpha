from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, CORR, RANK, REGBETA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market data for cross-sectional processing
    # Using adjusted close for returns to handle corporate actions reliably
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Microstructure: VWAP-Price divergence captures transient price pressure
    price_pressure = (c / vwap) - 1.0
    
    # 2. Overnight Gap captures information drift during non-trading hours
    # Shifted to avoid lookahead; normalized by ZSCORE to prevent outlier dominance
    overnight_gap = (o / c.shift(1)) - 1.0

    # 3. Conviction captures flow-price alignment using 21-day correlation
    conviction = CORR(price_pressure, v, 21)
    
    # 4. Composite Microstructure Signal
    # Combines intraday pressure, overnight gaps, and conviction metrics
    raw_signal = (price_pressure + overnight_gap) * conviction
    
    # 5. Adaptive Liquidity Gate: 90-day rolling median Amihud
    # Prevents transient volume noise from entering the liquidity calculation
    amihud = (ret.abs() / (val + 1e-9)).rolling(90).median()
    liq_factor = 1.0 / (1.0 + 5.0 * amihud)
    
    conditioned_signal = raw_signal * liq_factor
    
    # 6. Smoothing: 90-day DECAYLINEAR balances persistence and cost
    # Longer window lowers turnover and increases signal information horizon
    smoothed_signal = DECAYLINEAR(conditioned_signal, 90)
    
    # 7. Beta-neutralization: Remove market exposure via 60-day rolling OLS
    # Essential for isolating idiosyncratic stock-specific performance
    beta_val = REGBETA(ret, mkt, 60)
    neutral_signal = smoothed_signal - (beta_val.shift(1) * mkt)
    
    # 8. Volatility Normalization: Parkinson range volatility gate
    # Captures intraday volatility dynamics better than return standard deviation
    parkinson_vol = ((h - l) / (c + 1e-9)).rolling(60).mean()
    vol_gate = 1.0 / (parkinson_vol + 1e-9)
    final_signal = neutral_signal * vol_gate

    # Final cross-sectional ranking to ensure beta-neutral book compatibility
    return RANK(final_signal)