from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, CORR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data for microstructure and reversal analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro Regime Filter: Sign of 60-day USDRUB trend
    # Used to switch signal polarity based on FX conditions
    usdrub_trend = (usdrub / usdrub.shift(60)) - 1.0
    regime_sign = np.sign(usdrub_trend)

    # 2. Improved Gap signal: include Parkinson volatility normalization
    # Filters overnight noise to isolate structural gap exhaustions
    parkinson_vol = np.log((high / (low + 1e-9)) + 1e-9) / (4 * np.log(2))
    gap = (open_p - close.shift(1)) / (close.shift(1) + 1e-9)
    gap_signal = RANK(gap / (parkinson_vol + 1e-4))
    
    # 3. Abnormal volume for liquidity conviction
    # Volume-price correlation identifies momentum-supported volume spikes
    vol_ma60 = TS_MEAN(volume, 60)
    abn_vol = volume / (vol_ma60 + 1e-9)
    vol_trend = CORR(RANK(ret), RANK(volume), 20)
    liq_conviction = abn_vol * (1 + vol_trend)
    
    # 4. VWAP Pressure signal
    # Captures intraday exhaustion relative to volume-weighted benchmarks
    vwap_pressure = (close / (vwap + 1e-9)) - 1.0
    
    # 5. Integrated signal construction with longer smoothing windows (60/120)
    # These lengths balance signal responsiveness against turnover regularizer costs
    gap_trend = EMA(gap_signal * RANK(liq_conviction), 60)
    pressure_trend = EMA(vwap_pressure, 120)
    
    # 6. Apply macro-regime modulation and final rank
    # regime_sign introduces exogenous context to the alpha
    raw_factor = (gap_trend - pressure_trend) * regime_sign
    
    return RANK(raw_factor)