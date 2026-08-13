# Factor `d5842fac` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ef50d377`; explore=`2bee9ca4`; inspirations=`fc1ad6c8`, `f45918e1`

## Why this mutation
The prior strategy suffered from excessive turnover due to short lookbacks and high-frequency microstructure components. This mutation increases smoothing windows to lower regularized costs and replaces noisy, linear trend-summation with liquidity-weighted, non-linear regime-aware mechanisms.

## Insights used
- [turnover_reduction][harmful][high]
- [strategy_mutation][beneficial][medium]
- [performance_gap][fragile][high]

## Concrete changes from the parent
1. **Increased signal smoothing windows and utilized decay-weighted moving averages to enhance signal persistence.** — High turnover (282.7) significantly damaged fitness; increasing the DECAYLINEAR windows from 60/120 to 252 bars forces the model to ignore transient noise, naturally reducing churn.
2. **Implemented non-linear regime conditioning by multiplying momentum signals with normalized macro-trend ranks.** — Replacing static linear summation with multiplicative interaction allows the alpha to sensitize to macro regimes without inflating turnover, addressing the poor Martin ratio by avoiding ill-conditioned markets.
3. **Integrated an Amihud-based liquidity filter directly into the signal normalization.** — Amihud-based filtering helps prioritize names where idiosyncratic signals are more reliable, effectively reducing the impact of liquidity-driven noise that previously caused high drawdown.

