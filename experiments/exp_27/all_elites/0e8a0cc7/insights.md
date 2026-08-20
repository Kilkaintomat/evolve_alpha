# Factor `0e8a0cc7` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`96d34d3c`; explore=`4365d8a0`; inspirations=`646b3b32`, `aedaa0f4`

## Why this mutation
The current overnight gap signal is noisy and ineffective; this mutation introduces a robust volume-normalized overnight reversal mechanism and replaces the rigid market-return scalar with a cross-sectional ZSCORE of returns to better capture relative market sensitivity.

## Insights used
- [strategy_mutation][harmful][high]
- [mechanism_change][beneficial][high]
- [policy_bias_optimization][harmful][medium]

## Concrete changes from the parent
1. **Replaced the global market-return scalar (1-mkt_ret) with a cross-sectional ZSCORE(ret) to capture relative market sensitivity.** — Global scalars are inefficient in beta-neutral books because they do not adjust for individual stock betas; using cross-sectional ZSCORE ensures the reversal logic is relative to the universe.
2. **Introduced volume-weighting by dividing the overnight gap by the turnover ratio.** — Filtering gaps by turnover (liquidity) reduces noise from illiquid, price-manipulated gaps, ensuring the signal relies on significant order flow.
3. **Reduced the DECAYLINEAR window from 60 to 8 bars.** — Overnight gap alpha is highly transient; shortening the decay window allows the factor to capture mean-reversion before the signal decays.

