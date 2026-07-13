from __future__ import annotations

import numpy as np
import pandas as pd

from helper import RANK, CORR, REGBETA, SIGN, EMA, TS_MEAN, SHIFT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract raw series and unstack them into wide format (dates x assets)
    # Using 'ret' for return calculations and 'mkt_ret' for beta estimation
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    
    # 2. Beta Estimation & Residualization
    # We estimate asset beta against the market over a stable 90-day window
    beta = REGBETA(ret, mkt_ret, 90)
    # Shift beta by 1 bar to strictly avoid any lookahead when residualizing today's return
    beta_shifted = SHIFT(beta, 1)
    # Subtract market exposure to obtain pure idiosyncratic returns
    ret_resid = ret - beta_shifted * mkt_ret
    
    # 3. Idiosyncratic Price Path Reconstruction
    # Cumulative sum of residual returns reconstructs the beta-neutral price trend path
    px_resid = ret_resid.cumsum()
    
    # 4. Multi-Horizon Trend Quality (R-Squared) Blend
    # 'ramp' acts as the independent time variable (0, 1, 2...) for our regressions
    ramp = pd.Series(np.arange(len(px_resid.index), dtype=float), index=px_resid.index)
    
    # We blend multiple horizons (40, 80, 120 bars) to capture different trend scales smoothly
    horizons = (40, 80, 120)
    trend_blend = None
    for H in horizons:
        # Calculate trailing rolling correlation of idiosyncratic price with time
        r = CORR(px_resid, ramp, H)
        # Sign-preserving R-squared (r * |r|) rewards strong positive/negative trends
        tq = r * r * SIGN(r)
        trend_blend = tq if trend_blend is None else trend_blend + tq
        
    # Average the trend quality across all horizons to produce a stable base signal
    trend_blend = trend_blend / float(len(horizons))
    
    # 5. Overnight Gap Indicator (Institutional Demand Sentiment)
    # Overnight return: today's open relative to yesterday's close
    close = panel["close"].unstack("secid")
    open_px = panel["open"].unstack("secid")
    # Use .where to safely handle zero or negative close values
    gap = open_px / SHIFT(close, 1).where(SHIFT(close, 1) > 0) - 1.0
    # Smooth with EMA(10) to reduce short-term noise and transaction churn
    smooth_gap = EMA(gap, 10)
    
    # 6. Volume Surge Multiplier (Liquidity & Conviction Filter)
    volume = panel["volume"].unstack("secid")
    # Long-term average volume to establish a scale baseline
    long_vol_ma = TS_MEAN(volume, 120)
    # Volume surge ratio scaled against the baseline
    raw_surge = volume / long_vol_ma.where(long_vol_ma > 0)
    # EMA(15) is applied to prevent high-frequency churn from single-day volume spikes
    smooth_surge = EMA(raw_surge, 15)
    
    # 7. Cross-Sectional Ranking and Multi-Factor Interaction
    # Rank the slow trend and overnight gap components to make them scale-invariant
    rank_trend = RANK(trend_blend)
    rank_gap = RANK(smooth_gap)
    # Combine the trend and sentiment signals additively
    combined_signal = rank_trend + rank_gap
    
    # Rank the volume surge component and offset it by 1.0 to form an amplification multiplier [1, 2]
    # This scale-invariant multiplier systematically overweights high-conviction trends
    vol_multiplier = 1.0 + RANK(smooth_surge)
    
    # Interactivity step: amplify the trend/sentiment signal with volume support
    final_signal = combined_signal * vol_multiplier
    
    # 8. Post-Processing and Smoothing for Low Turnover
    # Apply EMA(10) to the final combined signal to smooth daily rank oscillations
    smooth_final = EMA(final_signal, 10)
    
    # Return the clean cross-sectional rank of the smoothed signal
    return RANK(smooth_final)