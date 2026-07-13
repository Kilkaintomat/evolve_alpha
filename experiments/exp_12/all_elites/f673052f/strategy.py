from __future__ import annotations

import numpy as np
import pandas as pd

from helper import RANK, CORR, REGBETA, SIGN, EMA, SHIFT, DECAYLINEAR, TS_RANK


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract raw series and unstack them into wide format (dates x assets)
    # Using 'ret' for return calculations and 'mkt_ret' for beta estimation
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    close = panel["close"].unstack("secid")
    open_px = panel["open"].unstack("secid")
    volume = panel["volume"].unstack("secid")
    
    # 2. Beta Estimation & Idiosyncratic Residualization
    # Estimate asset beta against the market over a stable 90-day window
    beta = REGBETA(ret, mkt_ret, 90)
    # Shift beta by 1 bar to strictly avoid any lookahead when residualizing today's return
    beta_shifted = SHIFT(beta, 1)
    # Subtract market exposure to obtain pure idiosyncratic returns
    ret_resid = ret - beta_shifted * mkt_ret
    
    # 3. Idiosyncratic Price Path Reconstruction
    # Cumulative sum of residual returns reconstructs the beta-neutral price trend path
    px_resid = ret_resid.cumsum()
    
    # 4. Trend Quality (R-Squared) Calculation
    # Use a single, slow, robust horizon of 90 bars to simplify calculations and avoid redundant horizon correlation
    ramp = pd.Series(np.arange(len(px_resid.index), dtype=float), index=px_resid.index)
    r = CORR(px_resid, ramp, 90)
    trend_quality = r * r * SIGN(r)
    
    # 5. Standardized Overnight Gap (Institutional Demand Sentiment)
    # Overnight return: today's open relative to yesterday's close
    prev_close = SHIFT(close, 1)
    gap = open_px / prev_close.where(prev_close > 0) - 1.0
    # Standardize cross-sectionally before smoothing to prevent high-priced stock outliers from dominating
    gap_ranked = RANK(gap)
    smooth_gap = EMA(gap_ranked, 15)
    
    # 6. Symmetrical Volume-Sourced Conviction Amplification
    # Center the trend and sentiment signals to make them zero-mean [-0.5, 0.5]
    rank_trend = RANK(trend_quality) - 0.5
    rank_gap = RANK(smooth_gap) - 0.5
    combined_signal = rank_trend + rank_gap
    
    # Use a robust, scale-invariant TS_RANK of volume smoothed via EMA to define conviction
    vol_rank = TS_RANK(volume, 120)
    smooth_surge = EMA(vol_rank, 15)
    
    # Scale-invariant multiplier [1, 2] acting on the signal
    vol_multiplier = 1.0 + RANK(smooth_surge)
    
    # Multiplying the centered signal by the multiplier symmetrically amplifies both long and short extremes on high volume
    final_signal = combined_signal * vol_multiplier
    
    # 7. Post-Processing and Smoothing for Low Turnover
    # Apply DECAYLINEAR(30) to smooth the signal and minimize transaction costs and turnover penalty
    smooth_final = DECAYLINEAR(final_signal, 30)
    
    # Return the clean cross-sectional rank of the smoothed signal
    return RANK(smooth_final)