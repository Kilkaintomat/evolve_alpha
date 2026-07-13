from __future__ import annotations

import numpy as np
import pandas as pd

from helper import RANK, CORR, REGBETA, SIGN, EMA, TS_MEAN, SHIFT, DECAYLINEAR, LOG


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract raw series and unstack them into wide format (dates x assets)
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    close = panel["close"].unstack("secid")
    open_px = panel["open"].unstack("secid")
    turnover = panel["turnover"].unstack("secid")
    value = panel["value"].unstack("secid")
    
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
    
    # 4. Multi-Horizon Trend Quality (R-Squared) Blend with Slope Direction
    # 'ramp' acts as the independent time variable (0, 1, 2...) for our regressions
    ramp = pd.Series(np.arange(len(px_resid.index), dtype=float), index=px_resid.index)
    
    # We use a streamlined dual-horizon blend (60 and 120 bars) to capture medium and slow trends
    horizons = (60, 120)
    trend_blend = None
    for H in horizons:
        # Calculate trailing rolling correlation of idiosyncratic price with time
        r = CORR(px_resid, ramp, H)
        # Use the REGBETA slope of px_resid against ramp as a more stable direction indicator than CORR sign
        slope = REGBETA(px_resid, ramp, H)
        # Sign-preserving R-squared (r * r) combined with slope sign rewards stable trend directions
        tq = r * r * SIGN(slope)
        trend_blend = tq if trend_blend is None else trend_blend + tq
        
    # Average the trend quality across the two horizons
    trend_blend = trend_blend / float(len(horizons))
    
    # 5. Logged Overnight Gap Indicator (Institutional Demand Sentiment)
    # Log ratio of today's open relative to yesterday's close prevents high-priced outliers from dominating
    gap = LOG(open_px / SHIFT(close, 1).where(SHIFT(close, 1) > 0))
    # Standardize the gap cross-sectionally via RANK to establish relative institutional demand
    standardized_gap = RANK(gap)
    # Smooth with EMA(10) to reduce short-term noise and transaction churn
    smooth_gap = EMA(standardized_gap, 10)
    
    # 6. Turnover-Ratio Surge Multiplier (Liquidity & Institutional Conviction Filter)
    # Long-term average turnover to establish a scale baseline
    long_turn_ma = TS_MEAN(turnover, 120)
    # Turnover surge ratio scaled against the baseline, capturing active institutional accumulation
    raw_surge = turnover / long_turn_ma.where(long_turn_ma > 0)
    # EMA(15) is applied to prevent high-frequency churn from single-day turnover spikes
    smooth_surge = EMA(raw_surge, 15)
    
    # 7. Amihud Illiquidity Capture (Microstructure Liquidity Premium)
    # Russian equities exhibit strong liquidity-driven retail and institutional flow dynamics
    # Absolute return divided by ruble value turnover captures price impact / illiquidity
    daily_amihud = ret.abs() / value.where(value > 0)
    # Smooth over a slow 60-day window to maintain low turnover
    amihud_smooth = EMA(daily_amihud, 60)
    # Liquid assets tend to outperform in emerging markets (positive institutional flow premium)
    rank_amihud = RANK(amihud_smooth) - 0.5
    
    # 8. Cross-Sectional Ranking and Multi-Factor Interaction
    # Center the ranks around zero so that positive values represent longs and negative represent shorts
    rank_trend = RANK(trend_blend) - 0.5
    rank_gap = RANK(smooth_gap) - 0.5
    
    # Blend trend, overnight sentiment, and subtract illiquidity (favoring highly liquid names)
    combined_signal = rank_trend + rank_gap - 0.3 * rank_amihud
    
    # Asymmetric turnover conditioning: 
    # Under positive trend, high turnover amplifies the long signal.
    # Under negative trend, high turnover dampens the short signal (potential capitulation / absorption).
    turn_rank = RANK(smooth_surge)
    
    # Construct masks for trend direction
    pos_mask = (trend_blend > 0) * 1.0
    neg_mask = 1.0 - pos_mask
    
    # Multiplier: [1.0, 2.0] for positive trends, [0.5, 1.0] (dampening) for negative trends
    vol_multiplier = pos_mask * (1.0 + turn_rank) + neg_mask * (1.0 - turn_rank * 0.5)
    
    # Interactivity step: apply the asymmetric turnover conditioning to the zero-centered signal
    final_signal = combined_signal * vol_multiplier
    
    # 9. Post-Processing and Smoothing for Low Turnover
    # Apply a slower DECAYLINEAR(45) to smooth daily rank oscillations and minimize turnover penalty
    smooth_final = DECAYLINEAR(final_signal, 45)
    
    # Return the clean cross-sectional rank of the smoothed signal
    return RANK(smooth_final)