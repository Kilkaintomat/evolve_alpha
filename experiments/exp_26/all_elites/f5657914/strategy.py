from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN, SIGNEDPOWER, RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core market primitives
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure Signal: VWAP drift relative to close
    # Captures intraday mean-reversion signals against volume-weighted benchmarks
    vwap_pressure = (close / (vwap + 1e-9)) - 1.0

    # 2. Parkinson Volatility: Intraday range proxy for regime-dampening
    # Normalized to dampen impact of extreme market stress periods
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(20).mean()
    vol_dampener = 1.0 / (1.0 + RANK(parkinson.pow(0.5)))

    # 3. Structural Liquidity Filter
    # 120-day mean identifies persistent liquidity vs transient volume bursts
    adv_window = TS_MEAN(vol, 120)
    liq_norm = turnover / (adv_window + 1e-6)

    # 4. Macro-regime filter: USDRUB trend adaptation
    usdrub_trend = (usdrub / usdrub.shift(20)) - 1.0
    macro_multiplier = 1.0 + usdrub_trend

    # 5. Signal Synthesis with Path Quality Filter
    # RSQUARE_T evaluates the stability of the price return trend over 60 days
    # This suppresses signal noise in low-conviction/sideways markets
    raw_signal = (vwap_pressure * liq_norm) * vol_dampener * macro_multiplier
    trend_strength = RSQUARE_T(ret, 60)
    signal_with_quality = raw_signal * trend_strength

    # 6. Apply decay to ensure stability and reduce turnover
    decayed_signal = DECAYLINEAR(signal_with_quality, 45)

    # 7. Final Ranking using non-linear scaling
    # SIGNEDPOWER increases the cross-sectional weight of tail performers
    # ZSCORE(RANK) ensures the output is standard normal for projection
    ranked_signal = RANK(decayed_signal)
    final_rank = SIGNEDPOWER(ZSCORE(ranked_signal), 2.0)

    return final_rank