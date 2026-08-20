from __future__ import annotations
import numpy as np
import pandas as pd
from helper import TS_MEAN, TS_STD, RANK, DECAYLINEAR, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, volume, and value data for microstructure analysis
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Stabilized VWAP Deviation proxy
    # Using a 5-day moving average of VWAP reduces noise compared to daily point estimates
    vwap_ma = EMA(vw, 5)
    vwap_spread = (vwap_ma - c) / (c + 1e-8)
    
    # 2. Liquidity: Volume-weighted normalization
    turnover_ratio = vol / TS_MEAN(vol, 60)
    signal = vwap_spread * turnover_ratio

    # 3. Macro-Conditioning: Interaction with FX trend to adapt to regime shifts
    # 20-day trend in USDRUB captures local liquidity regime dynamics
    fx_trend = (fx / fx.shift(20)) - 1
    signal = signal * fx_trend

    # 4. Dynamic Scaling: Adapt signal to 20-day volatility regime
    volatility = TS_STD(ret, 20)
    scaled_signal = (signal - TS_MEAN(signal, 30)) / (volatility + 1e-8)

    # 5. Amihud Liquidity Filter: Multiplicative damping of noisy instruments
    # Using absolute returns per unit of value to penalize high-impact/low-conviction trades
    amihud = abs(ret) / (val.replace(0, np.nan) + 1e-6)
    amihud_rank = RANK(amihud)
    filtered_signal = scaled_signal * (1.0 - 0.5 * amihud_rank)

    # 6. Smoothing: Reduced 20-day DECAYLINEAR to catch faster microstructure alpha
    smoothed_signal = DECAYLINEAR(filtered_signal, 20)

    # 7. Final Normalization: RANK ensures cross-sectional neutrality for book constraints
    return RANK(smoothed_signal)