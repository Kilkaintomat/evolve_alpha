from __future__ import annotations

import pandas as pd

from helper import DECAYLINEAR, RANK, REGBETA, TS_MEAN, ZSCORE, TS_STD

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
    # --- Volume Surge Component ---
    # Daily volume in shares
    vol = panel["volume"].unstack("secid")
    # Calculate volume surge using DECAYLINEAR: short-term decayed mean volume vs long-term decayed mean volume
    # This captures a burst of unusually high volume while allowing for adaptive decay.
    # Adjusted decay periods to 20 and 90 bars, exploring `window_length_tuning` insight for `volume_surge`.
    volume_surge = DECAYLINEAR(vol, 20) / DECAYLINEAR(vol, 90)
    # Rank normalize the volume surge cross-sectionally to make it comparable
    volume_surge_factor = RANK(volume_surge)

    # --- Residual Momentum Component ---
    # Daily total returns for individual securities
    ret = panel["ret"].unstack("secid")
    # Daily return of IMOEX (market return), constant across securities for each day
    mkt = panel["mkt_ret"].groupby(level="begin").first()

    # Calculate beta with an adjusted 60-bar window to capture dynamic market exposure.
    beta = REGBETA(ret, mkt, 60)

    # Calculate residuals: security return minus market return adjusted by lagged beta.
    # beta.shift(1) prevents look-ahead bias, using the previous day's beta to calculate today's residual.
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))

    # Calculate momentum using DECAYLINEAR of residuals.
    # Adjusted decay lengths for `residual_momentum` to be 90 and 30 bars, addressing `decay_linear_windows` insight.
    long_decay_resid = DECAYLINEAR(resid, 90)
    short_decay_resid = DECAYLINEAR(resid, 30)

    # The residual momentum is the difference between slow and fast smoothed residual components.
    residual_momentum = long_decay_resid - short_decay_resid
    # Z-score normalize the residual momentum cross-sectionally for blending.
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

    # Scale illiquidity by the inverse of its rolling standard deviation. (Insight: scaling_method_choice)
    std_dev = TS_STD(illiq_unscaled, 60)
    # Ensure std_dev is not zero to prevent division by zero, use a small epsilon if it is.
    std_dev = std_dev.where(std_dev != 0, 1e-6)
    illiq = illiq_unscaled * (1 / std_dev)

    # Calculate illiquidity momentum: long-term average illiquidity minus short-term average.
    # Adjusting window lengths to (120, 60) for a more responsive signal.
    long_term_illiq_mean = TS_MEAN(illiq, 120)
    short_term_illiq_mean = DECAYLINEAR(illiq, 60)

    # The illiquidity momentum indicates if illiquidity is increasing (positive) or decreasing (negative)
    illiq_mom = long_term_illiq_mean - short_term_illiq_mean
    illiq_mom_factor = RANK(illiq_mom)

    # --- Close-to-Close Momentum Component ---
    # Calculate simple close-to-close return.
    close = panel["adj_close"].unstack("secid")
    # Use a 20-bar DECAYLINEAR for close-to-close momentum, capturing recent price trends.
    close_momentum = DECAYLINEAR(close.pct_change(), 20)
    close_momentum_factor = RANK(close_momentum)

    # --- Combined Factor ---
    # Collect all factors and their corresponding weights for alpha_blend.
    factors_to_blend = [
        volume_surge_factor,
        residual_momentum_factor,
        overnight_momentum_factor,
        illiq_mom_factor,
        close_momentum_factor # Newly added momentum component
    ]
    # Tunable weights for combining the normalized components, addressing `component_weighting` insight.
    # Weights are initially set to explore a specific distribution with the new component.
    weights = [
        0.25, # Weight for volume surge component
        0.25, # Weight for residual momentum component
        0.20, # Weight for overnight momentum component
        0.15, # Weight for illiquidity momentum component
        0.15  # Weight for new close-to-close momentum component
    ]

    # Use the alpha_blend helper function to combine and normalize factors.
    combined_factor = alpha_blend(factors_to_blend, weights)

    return combined_factor