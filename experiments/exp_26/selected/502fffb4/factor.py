from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core market data extracted for cross-sectional processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Structural Trend Momentum: 240-day decay for stable, institutional-grade persistence
    # Using volume-conviction to capture the strength behind price movements
    vol_conviction = EMA(vol, 240) / (TS_MEAN(vol, 240) + 1e-9)
    trend = DECAYLINEAR(ret * vol_conviction, 240)

    # 2. Intraday Pressure: VWAP-to-Close capture of institutional accumulation/distribution
    # This replaces the noisy overnight gap signal to improve signal-to-noise ratio
    intraday_pressure = (close / (vwap + 1e-9) - 1.0)

    # 3. Amihud-weighted Microstructure: Liquidity-adjusted reversion signal
    # Amihud penalizes price noise in low-liquidity stocks to prevent turnover-bloated short entries
    amihud = ret.abs() / (turnover + 1e-9)
    micro_reversion = -1.0 * intraday_pressure * RANK(amihud)

    # 4. Volatility Gate: Parkinson dampener tuned to suppress high-noise regimes
    # Exponent 0.5 balances signal capacity and volatility noise management
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson).pow(0.5))

    # 5. Macro-Regime Conditioning: USD-trend sensitivity filter
    # Dynamically scales signal weights based on macro-environment instability
    usd_trend = (usdrub / usdrub.shift(60)) - 1.0
    macro_gate = 1.0 - RANK(usd_trend.abs().rolling(60).std())

    # 6. Signal Synthesis: Combined components with lower-churn weights
    # Emphasizing trend (0.6) and pressure (0.4) reduces excessive signal churn 
    raw_signal = (0.6 * ZSCORE(trend) + 0.4 * ZSCORE(micro_reversion)) * vol_gate * macro_gate

    # Final output as RANK to support B2 projection and beta-neutral book construction
    return RANK(raw_signal)