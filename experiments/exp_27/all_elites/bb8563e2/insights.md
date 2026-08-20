# Factor `bb8563e2` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`45f1e0d9`; explore=`8865a0be`; inspirations=`598c0f6a`, `02e208af`

## Why this mutation
The prior strategy suffered from excessive churn due to a 15-day decay and non-linear power scaling. I replaced the power-based tail weighting with a linear approach and extended the signal persistence window to 45 days, while replacing the noisy vol-of-vol filter with a more stable, liquidity-aware Amihud-style illiquidity adjustment to improve the Martin ratio and lower turnover.

## Insights used
- turnover_reduction
- mechanism_tuning
- policy_bias

## Concrete changes from the parent
1. **Increased temporal smoothing window from 15 to 45 days and replaced non-linear SIGNEDPOWER(1.5) with linear scaling.** — High turnover was identified as the primary fitness drain. Increasing the decay window reduces churn, while reverting to linear scaling avoids overweighting noisy extreme values, leading to a more robust, low-turnover beta-neutral book.
2. **Replaced the volatile vol-of-vol noise filter with a more stable Amihud-style illiquidity proxy.** — The previous noise filter caused extreme signal spikes during volatile periods, increasing drawdown. An Amihud-inspired adjustment (daily return normalized by ruble turnover) captures structural liquidity risk, which is a more persistent source of alpha.

