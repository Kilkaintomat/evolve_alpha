# Factor `b8eb36ce` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`435ad55b`; explore=`8723f1ad`; inspirations=`b0bd85d0`, `feec0956`

## Why this mutation
I am combining the robust intraday volatility features from the high-performing parent with a new macro-conditioned liquidity-shock mechanism. This approach addresses the high-turnover weakness of the original by replacing binary logic with continuous ZSCORE ranking and introducing a structural macro-tilt.

## Insights used
- turnover_optimization
- mechanism_tuning
- new_mechanism

## Concrete changes from the parent
1. **Replaced binary, high-churn logic with a continuous rank-based interaction model.** — Binary signals cause excessive turnover and rank instability; switching to continuous metrics like ZSCORE ensures the factor is smoother and more responsive to cross-sectional shifts without triggering transaction costs.
2. **Introduced a macro-contextual liquidity-shock component using USDRUB volatility.** — Integrating exogenous macro data helps decouple the factor from simple momentum clones, exploiting regime-sensitive liquidity frictions that persist across market cycles.

