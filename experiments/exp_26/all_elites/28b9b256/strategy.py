from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector operations
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    prev_c = c.shift(1)
    usdrub = panel['usdrub'].unstack('secid')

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

    # 4. Volatility Term Structure: Garman-Klass volatility to filter noise
    # Using OHLC to better capture intraday volatility and filter stable regimes
    gk_vol = (0.5 * np.log(h / l)**2 - (2 * np.log(2) - 1) * np.log(c / o)**2).rolling(20).mean()
    vol_gate = 1.0 / (1.0 + gk_vol.clip(0))

    # 5. Alpha synthesis: Spread friction filtered by gap, macro, and volatility
    # Using vol_gate to dampen signal when volatility is excessively high
    raw_signal = - (gap * spread * macro_bias * vol_gate)

    # 6. Smoothing: 40d EMA improves signal persistence and reduces turnover
    # Balances responsiveness with the high turnover penalty across the fitness span
    smoothed = EMA(raw_signal, 40)

    # 7. Cross-sectional RANK to enforce distribution stationarity
    # Robust against outliers and ensures the B2 projection works on normalized ranks
    return RANK(smoothed)