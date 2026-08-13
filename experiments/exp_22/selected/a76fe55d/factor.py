from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RSQUARE_T, RANK, TS_MEAN, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing
    # c = price, v = volume, h = high, l = low, r = daily return
    c = panel['close'].unstack('secid')
    v = panel['value'].unstack('secid')
    r = panel['ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Price-Volume Trend Quality: Linearity of price over 30 days
    # RSQUARE_T measures consistency of the trend, acting as a filter for 'genuine' momentum
    linearity = RSQUARE_T(c, 30)
    
    # 2. Refined Liquidity: Relative turnover vs 60d average
    # Captures volume-confirmed moves rather than retail drift
    turnover_ratio = v / (TS_MEAN(v, 60).replace(0, 1e-9))
    vol_weight = RANK(turnover_ratio)
    
    # 3. Volatility Normalization: Parkinson Range (Intraday volatility)
    # Provides a more stable denominator than return-standard deviation, reducing signal noise
    parkinson = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_norm = EMA(parkinson, 20)
    
    # 4. Composite Trend Signal: Combining linearity with volume-weighting, normalized by volatility
    # Using a 1e-9 replace to avoid division by zero errors
    raw_trend = (linearity * vol_weight) / (vol_norm + 1e-9)
    
    # 5. Mean Reversion Mitigation: 21d reversal window
    # Lengthened from 5 to 21 days to reduce turnover and align with longer-term trend decay
    # Using tanh to force values into a bounded space to prevent outlier influence
    rev = np.tanh(r.rolling(21).sum())
    
    # 6. Final Signal Construction: Combining trend and dampened reversal
    # Subtraction of reversal ensures the model does not chase overextended price moves
    # Final output is ranked to ensure cross-sectional stationarity
    final_signal = RANK(raw_trend) - 0.3 * RANK(rev)
    
    return RANK(final_signal)