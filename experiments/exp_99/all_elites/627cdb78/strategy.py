from __future__ import annotations

import numpy as np
import pandas as pd

from helper import CORR, DECAYLINEAR, RANK, REGBETA, SCALE, TS_MAX, TS_MEAN, TS_MIN, ZSCORE


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking necessary columns for easier manipulation
    close = panel["close"].unstack("secid")
    adj_close = panel["adj_close"].unstack("secid")  # Adjusted close for returns
    ret = panel["ret"].unstack("secid")  # Daily total returns
    value = panel["value"].unstack("secid")  # Daily turnover in RUB
    volume = panel["volume"].unstack("secid")  # Daily shares traded
    hi = panel["high"].unstack("secid")  # Daily high price
    lo = panel["low"].unstack("secid")  # Daily low price
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # IMOEX daily return

    # --- Factor Component 1: Residual Momentum (inspired by successful child) ---
    # Calculate rolling beta of each security against the market
    # Using a 90-day window for beta calculation to capture medium-term market sensitivity based on successful lineage
    beta_momentum = REGBETA(ret, mkt, 90)

    # Calculate residual returns, subtracting market-driven returns
    # Shift beta by one day to avoid look-ahead bias, as today's beta predicts tomorrow's market sensitivity
    resid_ret_momentum = ret.sub(beta_momentum.shift(1).mul(mkt, axis=0))

    # Cumulative sum of residual returns over a 21-day window to form residual momentum
    # A shorter window (21 days) for momentum captures recent price action more effectively
    residual_momentum = TS_MEAN(resid_ret_momentum, 21).fillna(0)

    # --- Factor Component 2: Amihud Illiquidity (refined from Parent 1) ---
    # Calculate rolling beta for Amihud illiquidity
    # Using a 90-day window for beta calculation, consistent with momentum
    beta_amihud = REGBETA(ret, mkt, 90)

    # Calculate residual returns for illiquidity measure
    resid_ret_amihud = ret.sub(beta_amihud.shift(1).mul(mkt, axis=0))

    # Calculate Amihud illiquidity using the absolute value of residual returns
    # This aims to capture idiosyncratic illiquidity, removing market-wide effects
    # Scaled by 1e6 for numerical manageability, though ranking is scale-invariant
    # `.where(value > 0)` protects against division by zero for securities with no trading value
    # Using a small epsilon to avoid division by zero when value == 0 after .where
    illiq_amihud = 1e6 * resid_ret_amihud.abs() / value.where(value > 0).replace(0, 1e-9)

    # Compute the 42-day trailing mean of the residual illiquidity
    # A 42-day window provides a smoother signal, reducing noise from daily fluctuations and is inspired by successful lineage
    smoothed_amihud_illiq = TS_MEAN(illiq_amihud, 42)

    # --- Factor Component 3: Corwin-Schultz Spread (refined from Parent 2) ---
    # Calculate daily log range
    hl = hi / lo
    lr = np.log(hl.where(hl > 0))

    # Calculate beta term for Corwin-Schultz
    beta_cs = lr ** 2 + lr.shift(1) ** 2

    # Calculate two-day high-low range
    hl2 = TS_MAX(hi, 2) / TS_MIN(lo, 2)
    gamma = np.log(hl2.where(hl2 > 0)) ** 2

    # Corwin-Schultz constant
    k = 3.0 - 2.0 * np.sqrt(2.0)

    # Estimate 'half-spread'
    # Ensure arguments to sqrt are non-negative
    alpha_arg1 = 2.0 * beta_cs
    alpha_arg2 = beta_cs
    alpha_arg3 = gamma / k

    alpha = (np.sqrt(alpha_arg1.clip(lower=0.0)) - np.sqrt(alpha_arg2.clip(lower=0.0))) / k - np.sqrt(alpha_arg3.clip(lower=0.0))

    # Effective spread calculation
    spread_cs = 2.0 * (np.exp(alpha) - 1.0) / (np.exp(alpha) + 1.0)
    spread_cs = spread_cs.replace([np.inf, -np.inf], np.nan).clip(lower=0.0)

    # A 42-day mean for the spread, consistent with Amihud illiquidity and observed in successful lineage
    smoothed_cs_spread = TS_MEAN(spread_cs, 42)

    # --- Combine and Rank Factors ---
    # Z-score each component cross-sectionally to normalize their scales
    # This ensures each factor contributes equally or proportionally to the final blended factor without being dominated by magnitude
    zscore_momentum = ZSCORE(residual_momentum)
    zscore_amihud_illiq = ZSCORE(smoothed_amihud_illiq)
    zscore_cs_spread = ZSCORE(smoothed_cs_spread)

    # Inverse Corwin-Schultz spread as lower spread implies higher liquidity, and we long illiquidity
    # Based on negative IC in Parent 2, implying the opposite direction was more predictive
    inverted_zscore_cs_spread = -zscore_cs_spread

    # Combine the Z-scored factors with equal weights in a simple sum
    # This creates a blended signal leveraging multiple sources of alpha
    combined_factor = zscore_momentum + zscore_amihud_illiq + inverted_zscore_cs_spread

    # Apply DECAYLINEAR smoothing to the combined factor over a 60-day period
    # This introduces a smooth temporal decay, giving more weight to recent signals
    final_factor = DECAYLINEAR(combined_factor, 60)

    # Rank the final factor cross-sectionally
    # Higher values of the final factor indicate stronger buy signals
    return RANK(final_factor)