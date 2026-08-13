# Factor `1b92e314` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`41b2adb7`; explore=`164a27db`; inspirations=`a0fe1db4`, `1a86bfb5`

## Why this mutation
The signal is improved by introducing a Parkinson volatility component to adjust for regime risk, while simultaneously reducing the DECAYLINEAR window to 30 days to improve responsiveness and martin_recency. This balances the need for lower turnover with the necessity of reacting faster to microstructure shifts.

## Insights used
- strategy_mutation
- strategy_mutation
- strategy_mutation

## Concrete changes from the parent
1. **Integrated a 60-day Parkinson range volatility dampener to adjust signal sensitivity to regime-specific price dispersion.** — Parkinson volatility provides a robust measure of price range that filters out noise in high-volatility regimes, leading to more stable factor ranking.
2. **Reduced the DECAYLINEAR window from 60 days to 30 days to enhance responsiveness.** — Improving responsiveness helps the signal exit stressed regimes faster, which is expected to mitigate the negative martin_recency observed in previous generations.

