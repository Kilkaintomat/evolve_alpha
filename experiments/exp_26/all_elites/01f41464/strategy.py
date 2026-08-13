from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector operations
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = panel['close'].unstack('secid').shift(1)
    v = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    c = panel['close'].unstack('secid')

    # 1. Multi-scale Corwin-Schultz spread proxy to stabilize liquidity friction
    # Combining 5d and 20d windows reduces noise compared to a single-scale estimate
    def get_spread(win):
        ratio = (np.log(h / l))**2
        beta = ratio.rolling(2).max().rolling(win).mean()
        gamma = (np.log(h.rolling(2).max() / l.rolling(2).min()))**2
        return (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma.clip(0) / (3 - 2 * np.sqrt(2)))

    spread = 0.5 * get_spread(5) + 0.5 * get_spread(20)

    # 2. Overnight liquidity gap: captures information diffusion gaps
    gap = (o - prev_c) / (c + 1e-9)
    
    # 3. Macro Filter: USDRUB trend condition to filter regime-inconsistent returns
    fx_trend = (usdrub / usdrub.shift(20)) - 1
    macro_bias = np.tanh(fx_trend * 10)

    # 4. Alpha synthesis: Spread friction as the base, filtered by gap and macro
    # Using macro_bias to sign-correct the signal based on FX regime
    raw_signal = - (gap * spread * macro_bias)

    # 5. Smoothing: 10d EMA reduces turnover while keeping signal reactive
    # Balances responsiveness (IC) with the high turnover penalty (regularizer)
    smoothed = EMA(raw_signal, 10)

    # 6. Cross-sectional RANK to enforce distribution stationarity
    # Robust against outliers and ensures the B2 projection works on normalized ranks
    return RANK(smoothed)