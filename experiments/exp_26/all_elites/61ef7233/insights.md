# Factor `61ef7233` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4a5feb5b`; explore=`9879e883`; inspirations=`2b706ae9`, `43ac2145`

## Why this mutation
The parent program suffers from high turnover and inconsistent alpha (Martin recency -2.553). By replacing static weightings with volume-weighted decay and introducing a dividend-yield interaction term, we aim to stabilize the signal and capture underexplored, persistent alpha sources while reducing unnecessary churn.

## Insights used
- strategy_mutation
- threshold_tuning

## Concrete changes from the parent
1. **Replaced static component weights with a volume-weighted decay mechanism for signal components.** — Static weights often fail to adapt to changing market conditions; this shift ensures that information-dense components are prioritized while smoothing out transient noise, which directly addresses the high turnover (147.3).
2. **Integrated dividend-yield interaction as a cross-sectional multiplier.** — Dividend-yield is a stable, persistent alpha source that is currently missing; interacting it with price-pressure signals helps identify higher-quality names with lower liquidity risk.

