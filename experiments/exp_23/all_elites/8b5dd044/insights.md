# Factor `8b5dd044` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b00463ca`; explore=`4226df26`; inspirations=`9377f032`, `6ce48835`

## Why this mutation
I am combining the macro-regime adaptability of the explore-parent with a more robust, low-turnover foundation. By replacing the noisy price-pressure signal with a liquidity-aware Amihud illiquidity measure and refining the volatility dampening, we expect to lower turnover while improving style-orthogonal alpha.

## Insights used
- turnover_optimization: High signal_turnover_ann (125.3) is significantly penalizing fitness (turnover_reg: 0.313). Current factor_autocorr_raw (0.148) is too low, indicating excessive daily churning.
- new_mechanism: Introduce an Amihud illiquidity measure or Corwin-Schultz spread as an alternative to price pressure to capture microstructure frictions without high turnover.
- volatility_scaling: The Parkinson range (prange) and 252-day realize_vol dampen logic creates too much noise in denominator. Consider scaling by a more robust volatility measure like Parkinson range over 20 days.

## Concrete changes from the parent
1. **Replaced high-churn microstructure price pressure with Amihud illiquidity.** — Amihud provides a more stable, information-rich signal regarding liquidity-based microstructure frictions, reducing the excess churn caused by daily price divergences.
2. **Switched from long-term volatility dampening to a 20-day Parkinson range window.** — Shortening the scale window to 20 days allows the signal to react faster to current market volatility regimes, preventing stale dampening factors from suppressing valid signals.
3. **Integrated macro-regime tilt using USDRUB trend.** — Preserves the unique, style-orthogonal mechanism of the exploration-archetype parent, which historically lowered style correlation.

