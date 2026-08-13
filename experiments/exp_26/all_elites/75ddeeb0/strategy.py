from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core price/volume primitives for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Trend Momentum: Increased smoothing to 252 days to improve persistence and decrease turnover.
    # Using volume-weighted returns helps ensure the trend is backed by trading conviction.
    vol_conviction = EMA(vol, 60) / (TS_MEAN(vol, 120) + 1e-9)
    trend = DECAYLINEAR(ret * vol_conviction, 252)

    # 2. Overnight Gap: Captures information imbalance between market sessions, adding a new anomaly source.
    overnight_gap = (open_p / close.shift(1)) - 1.0

    # 3. Macro-Regime Filter: Conditional USDRUB trend to flip signal sign during high volatility/macro shifts.
    # This helps improve performance consistency (Martin_recency) across varying market regimes.
    macro_trend = usdrub.diff(60).rolling(60).mean()
    macro_gate = np.sign(macro_trend)

    # 4. Volatility/Liquidity Gate: Parkinson volatility to exclude high-noise outliers.
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_liq_gate = 1.0 / (1.0 + RANK(parkinson))

    # 5. Microstructure Filter: Close-to-VWAP divergence proxy.
    micro_reversion = (close / (vwap + 1e-9)) - 1.0

    # 6. Signal Synthesis: Combine components with tail amplification via SIGNEDPOWER.
    # Weights balanced to emphasize the long-term trend, supplemented by gap and reversion signals.
    raw_signal = (0.6 * ZSCORE(trend) - 0.2 * ZSCORE(micro_reversion) + 0.2 * ZSCORE(overnight_gap)) * vol_liq_gate * (1.0 + 0.2 * macro_gate)
    final_signal = SIGNEDPOWER(raw_signal, 1.0)

    # 7. Final Ranking for Beta-Neutral book execution.
    return RANK(final_signal)