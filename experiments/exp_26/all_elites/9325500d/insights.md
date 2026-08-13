# Factor `9325500d` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`1e5a6eba`; explore=`5770d541`; inspirations=`495e4c36`, `9dad45b2`

## Why this mutation
The parent program suffers from excessive turnover and high autocorrelation due to an EMA(12) smoothing window that is too short for the 90-day trend decay. I am increasing the smoothing window to align with the information decay horizon, reducing turnover costs, and introducing a more stable liquidity proxy to improve signal quality.

## Insights used
- [strategy_mutation][beneficial][high]: High factor_autocorr_raw (0.971) and high signal_turnover_ann (41.3) indicate excessive smoothing via EMA(12). Reduce smoothing to improve responsiveness to short-term alpha signals.
- [strategy_mutation][beneficial][medium]: The trend component relies on a 90-day DECAYLINEAR. Given the information decay horizon is only 32.7 bars, matching the decay window to the information horizon might reduce noise.

## Concrete changes from the parent
1. **Adjusted smoothing window and decay parameters to align signal persistence with observed information decay.** — Increasing the EMA smoothing window to 30 and reducing the trend decay to 45 days balances the responsiveness of the alpha signal with the need to reduce harmful signal noise and turnover-related costs.
2. **Replaced the 2-day Corwin-Schultz mean with a 60-day EMA liquidity proxy.** — A longer window for the liquidity gate provides a more stable estimate of trading friction, preventing ephemeral market noise from impacting the ranking and reducing signal churn.

