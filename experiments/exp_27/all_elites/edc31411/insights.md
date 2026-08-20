# Factor `edc31411` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`2a02ab43`; explore=`9ddfd741`; inspirations=`e7482ed0`, `912df488`

## Why this mutation
I am combining the microstructure-based approach of the parent with the volatility-dampening mechanism of Inspiration 1 to improve drawdown management. By introducing a Parkinson-volatility regime filter and a longer-horizon EMA, I expect to reduce signal churn and stabilize Martin-recency metrics.

## Insights used
- [turnover_regularization][harmful][high]
- [information_horizon][fragile][high]
- [performance_gap][beneficial][medium]

## Concrete changes from the parent
1. **Introduced a Parkinson-volatility regime filter (high/low squared) to normalize raw signals and suppress noise.** — This filters alpha construction during high-volatility regimes where signals are typically noisy and prone to mean-reversion failures, improving Martin-recency.
2. **Increased the primary smoothing window from 60 to 90 bars while maintaining the EMA approach.** — This addresses high signal turnover and lag-1 autocorrelation, forcing more structural and persistent alpha capture at the cost of immediate responsiveness.

