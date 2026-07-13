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
    
    # We use a streamlined dual-horizon blend (60 and 120 bars) to capture medium and slow trends
    # while reducing collinearity between horizons (acted on [horizon_optimization] insight)
    horizons = (60, 120)
    trend_blend = None
    for H in horizons:
        # Calculate trailing rolling correlation of idiosyncratic price with time
        r = CORR(px_resid, ramp, H)
        # Sign-preserving R-squared (r * |r|) rewards strong positive/negative trends
        tq = r * r * SIGN(r)
        trend_blend = tq if trend_blend is None else trend_blend + tq
        
    # Average the trend quality across the two horizons
    trend_blend = trend_blend / float(len(horizons))
    
    # 5. Overnight Gap Indicator (Institutional Demand Sentiment)
    # Overnight return: today's open relative to yesterday's close
    close = panel["close"].unstack("secid")
    open_px = panel["open"].unstack("secid")
    # Use .where to safely handle zero or negative close values
    gap = open_px / SHIFT(close, 1).where(SHIFT(close, 1) > 0) - 1.0
    
    # Standardize the gap cross-sectionally via RANK to eliminate high-priced stock outliers
    # (acted on [mechanism_expansion] insight)
    standardized_gap = RANK(gap)
    # Smooth with EMA(10) to reduce short-term noise and transaction churn
    smooth_gap = EMA(standardized_gap, 10)
    
    # 6. Volume Surge Multiplier (Liquidity & Conviction Filter)
    volume = panel["volume"].unstack("secid")
    # Long-term average volume to establish a scale baseline
    long_vol_ma = TS_MEAN(volume, 120)
    # Volume surge ratio scaled against the baseline
    raw_surge = volume / long_vol_ma.where(long_vol_ma > 0)
    # EMA(15) is applied to prevent high-frequency churn from single-day volume spikes
    smooth_surge = EMA(raw_surge, 15)
    
    # 7. Cross-Sectional Ranking and Multi-Factor Interaction
    # Center the ranks around zero so that positive values represent longs and negative represent shorts
    rank_trend = RANK(trend_blend) - 0.5
    rank_gap = RANK(smooth_gap) - 0.5
    combined_signal = rank_trend + rank_gap
    
    # Asymmetric volume conditioning (acted on [interaction_tuning] insight):
    # Under positive trend, high volume amplifies the long signal.
    # Under negative trend, high volume dampens the short signal (potential capitulation).
    vol_rank = RANK(smooth_surge)
    
    # Construct masks for trend direction
    pos_mask = (trend_blend > 0) * 1.0
    neg_mask = 1.0 - pos_mask
    
    # Multiplier: [1.0, 2.0] for positive trends, [0.5, 1.0] (dampening) for negative trends
    vol_multiplier = pos_mask * (1.0 + vol_rank) + neg_mask * (1.0 - vol_rank * 0.5)
    
    # Interactivity step: apply the asymmetric volume conditioning to the zero-centered signal
    final_signal = combined_signal * vol_multiplier
    
    # 8. Post-Processing and Smoothing for Low Turnover
    # Apply EMA(20) to the final combined signal to smooth daily rank oscillations and reduce turnover
    # (acted on [turnover_reduction] insight)
    smooth_final = EMA(final_signal, 20)
    
    # Return the clean cross-sectional rank of the smoothed signal
    return RANK(smooth_final)