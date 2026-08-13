from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, ZSCORE, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack necessary primitives for factor calculation
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # Calculate residual returns to isolate stock-specific alpha
    beta = REGBETA(ret, mkt_ret, 60)
    resid_ret = ret - beta.shift(1) * mkt_ret

    # 1. Microstructure: Overnight gap and intraday drift
    # Captures price discovery inefficiencies across the close-open and open-close intervals
    overnight_gap = (open_p / close.shift(1)) - 1
    intraday_drift = (close / open_p) - 1

    # 2. Noise Filter: Parkinson Range Volatility (10-day)
    # Normalizing by Parkinson range focuses on intraday dispersion extremes, reducing noise
    parkinson_vol = np.sqrt(np.log(high/low)**2 / (4 * np.log(2)))
    noise_filter = 1.0 / (parkinson_vol.rolling(10).mean() + 1e-9)

    # 3. Macro-Regime Filter: USDRUB volatility to modulate signal intensity
    # Captures regime-sensitive alpha during FX-driven liquidity shifts
    fx_vol = usdrub.pct_change().rolling(20).std()
    regime_gate = RANK(fx_vol)

    # 4. Composite Alpha Mechanism: Interaction of microstructure residuals
    # Multiplicative interaction targets persistent microstructure anomalies and overnight information
    raw_signal = (RANK(overnight_gap) + RANK(intraday_drift)) * RANK(noise_filter)
    
    # Modulate signal by regime gate to avoid over-trading in high-noise macro periods
    final_signal = raw_signal * (0.5 + 0.5 * regime_gate)

    # 5. Cross-sectional Ranking:
    # ZSCORE(RANK) ensures the factor is stable for the beta-neutral projection engine
    return ZSCORE(RANK(final_signal))