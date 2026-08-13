# Factor `b9591cc2` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`43f157c5`; explore=`6d5f1d44`; inspirations=`adc74e75`, `ea981f10`

## Why this mutation
I am combining the microstructure signals from Parent 1 with the liquidity-adjustment mechanisms from Parent 2, while incorporating a new volatility-term-structure metric to enhance information horizon. This addresses the high-churn/low-IC issue by replacing rigid boolean filters with continuous, liquidity-aware scaling.

## Insights used
- [strategy_mutation][beneficial][high]
- [turnover_tuning][rigid][medium]
- [policy_bias_optimization][fragile][medium]

## Concrete changes from the parent
1. **Replaced static boolean macro filters with continuous, liquidity-adjusted sensitivity scores.** — Boolean filters create rank discontinuities and regime-traps. Continuous scaling preserves rank information in all market states, improving signal persistence.
2. **Integrated an Amihud-inspired illiquidity filter (abs(ret)/value) to dynamically scale away high-cost/low-alpha names.** — This reduces turnover by suppressing names that generate expensive, non-predictive trading volume, directly improving the turnover-adjusted fitness.
3. **Reduced DECAYLINEAR smoothing window to 15 days.** — The original 40-day window was too aggressive for the fast-moving microstructure signal, causing it to lag the alpha decay and lose predictive power.

