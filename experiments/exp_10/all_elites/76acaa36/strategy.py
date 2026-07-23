from __future__ import annotations

import pandas as pd

from helper import EMA, RANK, REGBETA, TS_MEAN, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # --- Volume Surge Component (from Parent 1) ---
    # Daily volume in shares
    vol = panel["volume"].unstack("secid")
    # Calculate volume surge: short-term mean volume vs long-term mean volume
    # This captures a burst of unusually high volume, indicating attention.
    volume_surge = TS_MEAN(vol, 5) / TS_MEAN(vol, 49)
    
    # Apply EMA to the volume surge ratio for smoothing, with an optimized window of 7.
    # This addresses the 'ema_smoothing_window' rigidity and aims for better signal persistence.
    smoothed_surge = EMA(volume_surge, 7)
    
    # Z-score normalize the smoothed volume surge cross-sectionally to make it comparable
    volume_surge_zscore = ZSCORE(smoothed_surge)

    # --- Residual Momentum Component (from Parent 2) ---
    # Daily total returns for individual securities
    ret = panel["ret"].unstack("secid")
    # Daily return of IMOEX (market return), constant across securities for each day
    mkt = panel["mkt_ret"].groupby(level="begin").first()

    # Calculate beta with a 63-bar window to capture dynamic market exposure.
    # This window is a reasonable balance for responsiveness.
    beta = REGBETA(ret, mkt, 63)

    # Calculate residuals: security return minus market return adjusted by lagged beta.
    # beta.shift(1) prevents look-ahead bias, using the previous day's beta to calculate today's residual.
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))

    # Calculate momentum using Exponential Moving Averages (EMA) of residuals.
    # EMA with a span of 252 for the long-term component (approx. 1 year) to capture slow trends.
    long_ema_resid = resid.ewm(span=252, adjust=False).mean()
    # EMA with a span of 21 for the short-term component (approx. 1 month) to capture faster trends.
    short_ema_resid = resid.ewm(span=21, adjust=False).mean()

    # The residual momentum is the difference between slow and fast smoothed residual components.
    # This '12-1' structure on residuals provides a market-neutral momentum signal.
    residual_momentum = long_ema_resid - short_ema_resid
    # Z-score normalize the residual momentum cross-sectionally for blending.
    residual_momentum_zscore = ZSCORE(residual_momentum)

    # --- New Price-Volume Interaction Component ---
    # Calculate the ratio of close price to VWAP, representing VWAP pressure.
    # This captures deviations from the volume-weighted average trading price.
    close_vwap_ratio = panel["close"].unstack("secid") / panel["vwap"].unstack("secid")
    
    # Rank the ratio cross-sectionally before smoothing to emphasize relative behavior.
    ranked_close_vwap = RANK(close_vwap_ratio)
    
    # Smooth the ranked ratio with EMA to create a persistent signal.
    # The window of 5 is chosen for initial exploration of this new feature.
    smoothed_close_vwap = EMA(ranked_close_vwap, 5)
    
    # Z-score normalize the smoothed close/vwap factor cross-sectionally.
    zscored_close_vwap = ZSCORE(smoothed_close_vwap)

    # --- Combined Factor ---
    # Combine the normalized volume surge, residual momentum, and new close-vwap components.
    # Instead of DECAYLINEAR, use a simple sum to provide equal static weighting to each component.
    # This addresses the 'factor_combination_weights' rigidity and 'low_rank_ic_and_ic_tstat' by exploring a new combination.
    combined_factor = volume_surge_zscore + residual_momentum_zscore + zscored_close_vwap

    # Rank the combined factor cross-sectionally to generate the final factor.
    # Higher ranks indicate a stronger combined signal, aiming to improve overall fitness.
    return RANK(combined_factor)