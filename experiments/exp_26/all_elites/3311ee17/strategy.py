from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core market primitives for signal synthesis
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    prev_c = c.shift(1)
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Multi-scale Corwin-Schultz spread proxy to stabilize liquidity friction
    # Combining 5d and 20d windows reduces noise compared to a single-scale estimate
    def get_spread(win):
        ratio = (np.log(h / (l + 1e-9)))**2
        beta = ratio.rolling(win).mean()
        gamma = (np.log(h.rolling(2).max().clip(1e-9) / l.rolling(2).min().clip(1e-9)))**2
        return (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma.clip(0) / (3 - 2 * np.sqrt(2)))

    # Blend spreads to capture both short-term market impact and long-term liquidity risk
    spread = 0.5 * get_spread(5) + 0.5 * get_spread(20)

    # 2. Volume-weighted Amihud illiquidity: identifies names with higher price sensitivity
    amihud = (ret.abs() / (val + 1e-6)).rolling(60).median()

    # 3. Overnight liquidity gap: captures information diffusion gaps
    gap = (o - prev_c) / (c + 1e-9)
    
    # 4. Macro Filter: USDRUB change to filter regime-inconsistent returns
    fx_change = (usdrub / usdrub.shift(1)) - 1
    macro_bias = np.tanh(fx_change * 50) # Use tanh for smooth, bounded regime conditioning

    # 5. Alpha synthesis: Spread friction and Amihud scaled by gap and macro bias
    # Incorporating amihud helps differentiate structural liquidity from noise
    raw_signal = - (gap * (spread + amihud) * macro_bias)

    # 6. Smoothing: 40d EMA significantly reduces turnover compared to 10d
    # This balances responsiveness with the high turnover penalty
    smoothed = EMA(raw_signal, 40)

    # 7. Cross-sectional RANK to enforce distribution stationarity
    # Robust against outliers and ensures the B2 projection works on normalized ranks
    return RANK(smoothed)