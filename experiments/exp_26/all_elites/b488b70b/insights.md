# Factor `b488b70b` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`46d91edd`; explore=`91cd8af6`; inspirations=`121487b7`, `3075352a`

## Why this mutation
The previous attempt at a complex multi-factor composite failed due to extreme turnover and short information horizons. This evolution simplifies the signal by replacing momentum-volume interactions with a pure microstructure mechanism (Corwin-Schultz spread), which provides a more robust, style-diverse alpha source.

## Insights used
- [strategy_mutation][harmful][high]: The signal information horizon (ic_decay_horizon_raw=1.0) is too short, leading to excessive turnover (100.9) and high costs. Increase the DECAYLINEAR smoothing window beyond 90 to prioritize persistent alpha.
- [strategy_mutation][beneficial][high]: The 'conviction' term (CORR(ret, v, 60)) is a classic momentum-volume interaction. Abandoning this 'momentum' family for a 'microstructure' mechanism (e.g., Corwin-Schultz spread) will reduce 'style_max_corr' and improve diversity.

## Concrete changes from the parent
1. **Implemented Corwin-Schultz spread estimation to capture microstructure alpha.** — Microstructure spreads are inherently more persistent and less correlated with traditional trend/momentum factors than volume-interaction measures. This shifts the alpha source to a more diverse niche.
2. **Increased signal persistence using a 120-bar DECAYLINEAR smoothing window.** — Based on the high turnover observed in previous iterations, a longer smoothing window is required to filter noise and lower the turnover penalty, ensuring the factor remains robust.

