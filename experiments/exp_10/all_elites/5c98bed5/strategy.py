from __future__ import annotations

import pandas as pd

from helper import DECAYLINEAR, RANK, REGBETA, TS_MEAN, ZSCORE, LOG

def alpha_blend(factors: list[pd.DataFrame], weights: list[float]) -> pd.DataFrame:
    # Helper function to blend multiple factors with given weights and normalize.
    # First Z-score each factor, then apply weights, sum, and finally rank the combination.
    if not factors or sum(weights) == 0:
        return pd.DataFrame() # Return empty if no factors or zero total weight
    
    # Z-score normalize each factor cross-sectionally
    normalized_factors = [ZSCORE(f) for f in factors]
    
    # Apply weights and sum them up
    weighted_sum = sum(nf * w for nf, w in zip(normalized_factors, weights))
    
    # Rank the final combined factor
    return RANK(weighted_sum)

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Tunable weights for combining the normalized components. Allowing the model to learn optimal contributions.
    VOLUME_SURGE_WEIGHT = 0.25  # Initial weight for volume surge component (component_weighting)
    RESIDUAL_MOMENTUM_WEIGHT = 0.25 # Initial weight for residual momentum component (component_weighting)
    OVERNIGHT_MOMENTUM_WEIGHT = 0.15 # Initial weight for overnight momentum component (component_weighting)
    ILLIQ_MOM_WEIGHT = 0.20 # Initial weight for illiquidity momentum component (component_weighting)
    PARKINSON_VOL_WEIGHT = 0.15 # Initial weight for Parkinson's volatility component (component_weighting)

    # --- Volume Surge Component ---
    # Daily volume in shares
    vol = panel["volume"].unstack("secid")
    # Calculate volume surge: short-term mean volume vs long-term mean volume
    # This captures a burst of unusually high volume, indicating attention.
    # Adjusted window lengths (10 and 60) for volume surge to explore better optimization. (window_length_optimization)
    volume_surge = TS_MEAN(vol, 10) / TS_MEAN(vol, 60)
    # Rank normalize the volume surge cross-sectionally to make it comparable
    # Changed to RANK from ZSCORE to explore alternative normalization. (Insight: normalization_method)
    volume_surge_factor = RANK(volume_surge)

    # --- Residual Momentum Component ---
    # Daily total returns for individual securities
    ret = panel["ret"].unstack("secid")
    # Daily return of IMOEX (market return), constant across securities for each day
    mkt = panel["mkt_ret"].groupby(level="begin").first()

    # Calculate beta with an adjusted 60-bar window to capture dynamic market exposure.
    # This explores a potentially more stable beta estimation by making it more responsive. (beta_window_optimization)
    beta = REGBETA(ret, mkt, 60)

    # Calculate residuals: security return minus market return adjusted by lagged beta.
    # beta.shift(1) prevents look-ahead bias, using the previous day's beta to calculate today's residual.
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))

    # Calculate momentum using DECAYLINEAR of residuals.
    # This explores a different time-decay weighting scheme for the residual momentum.
    # Using 60-bar and 20-bar DECAYLINEAR for slower and faster components, wider spread than before. (decaylinear_window_optimization)
    long_decay_resid = DECAYLINEAR(resid, 60)
    short_decay_resid = DECAYLINEAR(resid, 20)

    # The residual momentum is a ratio of slow and fast smoothed residual components to explore new mechanism interactions.
    # This could capture relative strength more effectively.
    # Using .where to explicitly handle division by zero for robustness, instead of a fragile ad-hoc epsilon. (robustness_epsilon)
    residual_momentum = long_decay_resid / short_decay_resid.where(short_decay_resid != 0, 1e-6)
    # Z-score normalize the residual momentum cross-sectionally for blending.
    # Changed to ZSCORE from RANK to explore alternative normalization. (Insight: normalization_method)
    residual_momentum_factor = ZSCORE(residual_momentum)

    # --- Overnight Momentum Component ---
    # Calculate overnight return: (open price / previous day's adjusted close) - 1
    # This captures the price movement between market close and next day's open.
    open_prices = panel["open"].unstack("secid")
    adj_close_shifted = panel["adj_close"].unstack("secid").shift(1)
    overnight_ret = open_prices.div(adj_close_shifted) - 1

    # Calculate momentum from overnight returns using DECAYLINEAR to smooth the signal.
    # A 20-bar window is used to capture recent overnight price trends.
    overnight_momentum = DECAYLINEAR(overnight_ret, 20)
    overnight_momentum_factor = RANK(overnight_momentum)

    # --- Illiquidity Momentum Component ---
    # Daily total returns for individual securities
    ret = panel["ret"].unstack("secid")
    # Daily turnover in rubles
    value = panel["value"].unstack("secid")

    # Calculate Amihud illiquidity: |return| per ruble of volume
    # Handle division by zero by using .where(value > 0) to avoid infinite values.
    illiq_unscaled = ret.abs() / value.where(value > 0)

    # Dynamically scale illiquidity by the inverse of its interquartile range (IQR).
    # This leverages a previously beneficial scaling method for better cross-sectional comparability.
    iqr = illiq_unscaled.quantile(0.75) - illiq_unscaled.quantile(0.25)
    # Ensure IQR is not zero to prevent division by zero, use a small epsilon if it is.
    iqr = iqr.where(iqr != 0, 1e-6)
    illiq = illiq_unscaled * (1 / iqr)  # Scale illiquidity by 1/IQR for normalization

    # Calculate illiquidity momentum: long-term average illiquidity minus short-term average.
    # Adjusting window lengths to (160, 45) for a more responsive signal (illiquidity_window_optimization)
    long_term_illiq_mean = TS_MEAN(illiq, 160)
    short_term_illiq_mean = DECAYLINEAR(illiq, 45)

    # The illiquidity momentum indicates if illiquidity is increasing (positive) or decreasing (negative)
    illiq_mom = long_term_illiq_mean - short_term_illiq_mean
    illiq_mom_factor = RANK(illiq_mom)

    # --- Parkinson's Volatility Component ---
    # This introduces a new path quality mechanism (new_mechanism_exploration)
    high = panel["high"].unstack("secid")
    low = panel["low"].unstack("secid")
    # Calculate Parkinson's volatility: log(high/low) smoothed by DECAYLINEAR with a 20-bar window.
    PARKINSON_VOL_WINDOW = 20 # Tunable window for smoothing Parkinson's volatility
    parkinson_volatility = DECAYLINEAR(LOG(high / low), PARKINSON_VOL_WINDOW)
    parkinson_volatility_factor = RANK(parkinson_volatility)

    # --- Combined Factor ---
    # Collect all factors and their corresponding weights for alpha_blend.
    factors_to_blend = [
        volume_surge_factor,
        residual_momentum_factor,
        overnight_momentum_factor,
        illiq_mom_factor,
        parkinson_volatility_factor
    ]
    # Using tunable weights for combining the normalized components. (component_weighting)
    weights = [
        VOLUME_SURGE_WEIGHT, # Tunable weight for volume surge component
        RESIDUAL_MOMENTUM_WEIGHT, # Tunable weight for residual momentum component
        OVERNIGHT_MOMENTUM_WEIGHT, # Tunable weight for overnight momentum component
        ILLIQ_MOM_WEIGHT,  # Tunable weight for illiquidity momentum component
        PARKINSON_VOL_WEIGHT # Tunable weight for Parkinson's volatility component
    ]

    # Use the alpha_blend helper function to combine and normalize factors.
    combined_factor = alpha_blend(factors_to_blend, weights)

    return combined_factor