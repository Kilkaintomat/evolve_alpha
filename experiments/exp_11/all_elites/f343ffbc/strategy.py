from __future__ import annotations

import pandas as pd
import numpy as np

from helper import EMA, RANK, REGBETA, TS_MEAN, TS_STD, ZSCORE, DECAYLINEAR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Unstack essential price, volume, and market return series
    open_px = panel["open"].unstack("secid")
    high_px = panel["high"].unstack("secid")
    low_px = panel["low"].unstack("secid")
    close_px = panel["close"].unstack("secid")
    volume = panel["volume"].unstack("secid")
    
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    
    # 2. Compute Parkinson range volatility using daily high and low to proxy intraday noise
    # Parkinson formula: log(H/L)^2 / (4 * log(2))
    log_hl = (high_px / (low_px + 1e-8)).apply(np.log)
    park_vol = (log_hl ** 2) / (4.0 * np.log(2.0))
    rolling_park_vol = TS_MEAN(park_vol, 21)
    
    # 3. Estimate market beta with a robust 75-bar rolling window
    beta = REGBETA(ret, mkt_ret, 75)
    
    # 4. Compute beta-residualized stock returns to isolate idiosyncratic returns
    # Shifting beta by 1 step prevents look-ahead information leakage
    res_ret = ret - beta.shift(1) * mkt_ret
    
    # 5. Extract macro series cleanly across names (representing domestic commodity exposure)
    usdrub = panel["usdrub"].unstack("secid").mean(axis=1)
    brent = panel["brent"].unstack("secid").mean(axis=1)
    
    # 6. Compute smooth macro changes using a 10-bar EMA and 5-bar delta
    usd_smooth = EMA(usdrub, 10)
    brent_smooth = EMA(brent, 10)
    usd_change = usd_smooth - usd_smooth.shift(5)
    brent_change = brent_smooth - brent_smooth.shift(5)
    
    # 7. Standardize macro changes over a rolling 126-bar window to prevent historical drift
    usd_clean = (usd_change - TS_MEAN(usd_change, 126)) / (TS_STD(usd_change, 126) + 1e-8)
    brent_clean = (brent_change - TS_MEAN(brent_change, 126)) / (TS_STD(brent_change, 126) + 1e-8)
    
    # 8. Formulate the petroruble regime: positive when Brent falls relative to USD changes
    macro_regime = usd_clean - brent_clean
    
    # 9. Estimate individual asset-specific sensitivity to Brent crude changes (domestic commodity dynamic)
    # Quantifying asset-level exposure to domestic currency and commodity moves
    brent_beta = REGBETA(res_ret, brent_change, 126)
    
    # 10. Align macro sensitivities by mapping ranked asset-level betas to standardized macro regimes
    # Z-scoring prevents outlier beta terms from dominating the cross-sectional ranking
    macro_tilt = ZSCORE(brent_beta).mul(macro_regime, axis=0)
    
    # 11. Scale volume to define a volume surge factor (liquidity protection)
    vol_surge = volume / (TS_MEAN(volume, 63) + 1e-8)
    
    # 12. Create a volume-conditioned volatility anomaly
    # High intraday volatility coupled with volume surges indicates execution friction (short candidate)
    volatility_factor = RANK(rolling_park_vol * vol_surge)
    
    # 13. Blend the volume-conditioned volatility anomaly with the macro-tilted factor
    # Combining a structural liquidity friction anomaly with fundamental macro alignments
    blended_factor = -1.0 * volatility_factor + RANK(macro_tilt)
    
    # 14. Apply a slow 45-day DECAYLINEAR filter to minimize turnover costs while preserving tails
    smoothed_ranks = DECAYLINEAR(RANK(blended_factor), 45)
    
    return RANK(smoothed_ranks)