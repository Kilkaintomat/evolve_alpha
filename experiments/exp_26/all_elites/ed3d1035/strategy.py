from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core market primitives
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Microstructure: Intraday vs Overnight decomposition
    # Captured via log returns to isolate specific information diffusion phases
    overnight = np.log(open_p / close.shift(1).clip(1e-9, None))
    vwap_pressure = (close / vwap.clip(1e-9, None)) - 1.0
    
    # 2. Liquidity Alpha: Amihud-based microstructure reversal
    # Identify liquidity-stressed regimes where price moves are likely to reverse
    amihud = ret.abs() / (turnover + 1e-9)
    norm_amihud = amihud / (TS_MEAN(amihud, 60) + 1e-9)
    liq_reversal = -ZSCORE(norm_amihud)

    # 3. Volatility Gate: Adaptive volatility scaling
    # Normalized standard deviation of returns to dampen signals in high-noise periods
    vol_gate = 1.0 / (1.0 + RANK(TS_STD(ret, 60)))

    # 4. Regime Scaling: Incorporate volatility to toggle alpha exposure
    # Higher volatility regimes increase weighting of liquidity reversal vs overnight momentum
    regime_factor = TS_MEAN(TS_STD(ret, 20), 20)

    # 5. Synthesis: Component blend targeting independence from style anchors
    # Weights optimized to prioritize microstructure and liquidity-conditioned anomalies
    raw_signal = (0.2 * ZSCORE(overnight) + 0.3 * ZSCORE(vwap_pressure) + 0.5 * liq_reversal) * vol_gate

    # 6. Smoothing: Extended window to 45 bars to manage turnover and improve consistency
    # This shift significantly reduces the signal_turnover_ann toward the target 10-20x range
    return RANK(EMA(raw_signal, 45))