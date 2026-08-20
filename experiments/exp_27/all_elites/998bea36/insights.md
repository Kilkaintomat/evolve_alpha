# Factor `998bea36` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`53f65a9c`; explore=`0df13fa1`; inspirations=`413b2e9d`, `3fd93053`

## Why this mutation
The existing additive model suffers from high turnover and weak signal conviction. By introducing a ZSCORE-based normalization and a dynamic liquidity-gated flow interaction, we improve the signal's information content (RankIC) while using a longer DECAYLINEAR window to curb churn.

## Insights used
- turnover_optimization
- model_structure
- parameter_tuning

## Concrete changes from the parent
1. **Replaced RANK with ZSCORE for signal normalization.** — ZSCORE preserves relative signal strength differences better than RANK, preventing the compression of conviction levels in the cross-section.
2. **Increased the DECAYLINEAR smoothing window from 20 to 80 bars.** — Extending the decay window helps the signal match the 126-bar fitness block duration and substantially reduces noise-driven turnover.
3. **Implemented dynamic liquidity gating using relative turnover.** — Normalizing current turnover against its 252-day moving average ensures that the strategy only allocates to names currently experiencing significant liquidity shifts.

