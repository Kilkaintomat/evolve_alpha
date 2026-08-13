# Factor `f3c648bc` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ee9c90c0`; explore=`22a15158`; inspirations=`91914eac`, `2ee77950`

## Why this mutation
I am introducing a multi-horizon decay mechanism to balance short-term responsiveness with turnover costs, while softening the regime filter to improve participation during non-trending periods. These changes address the identified rigidity and smoothing inefficiencies, aiming to improve both the Martin ratio and overall fitness.

## Insights used
- Factor is overly smoothed (DECAYLINEAR(90) and 0.995 autocorrelation) causing decay horizon inefficiency. Reduce smoothing window to ~20-30 to capture faster regime changes while maintaining turnover control.
- The regime filter (tanh(8 * (EMA60 - EMA252))) is too rigid. Evidence: martin_recency is -1.82. Soften the filter by reducing the tanh scalar from 8 to 2-4 for smoother signal activation.

## Concrete changes from the parent
1. **Implemented a dual-decay smoothing blend for alpha signals.** — Combining different smoothing windows (20 and 60 days) allows the signal to capture both rapid regime shifts and more persistent trends, reducing the reliance on a single, potentially lagging 90-day window.
2. **Reduced the tanh scalar in the market regime filter from 8.0 to 3.0.** — A lower scalar provides a more continuous output, preventing the filter from zeroing out the signal during periods of moderate market volatility, which should improve consistency and drawdown management.

