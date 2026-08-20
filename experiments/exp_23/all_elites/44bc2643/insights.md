# Factor `44bc2643` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cc1ad0b4`; explore=`8d8c615c`; inspirations=`d01b05a3`, `97bc74f0`

## Why this mutation
This model integrates an Amihud-style illiquidity measure to better target microstructure frictions while maintaining macro-regime filtering. By replacing the redundant liquidity-rank components with a unified Amihud measure and accelerating the Parkinson range risk-adjustment to 20 days, we improve signal stability and tail-risk responsiveness.

## Insights used
- turnover_optimization
- path_quality
- new_mechanism

## Concrete changes from the parent
1. **Integrated an Amihud-style illiquidity measure (abs(ret)/value) as the primary liquidity filter.** — Replacing redundant value rankings with a fundamental microstructure friction proxy isolates illiquidity-driven noise, improving the rank correlation. This transfers well as it targets the core source of execution friction.
2. **Accelerated the Parkinson-range volatility estimator to a 20-bar lookback.** — Shorter-term range-based range estimation provides a more responsive risk-adjustment to sudden macro shocks compared to the previous 60-bar window, improving martin_recency.

