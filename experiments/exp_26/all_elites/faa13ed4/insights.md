# Factor `faa13ed4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fc20d929`; explore=`d8551ab2`; inspirations=`3c92e39f`, `95613b3f`

## Why this mutation
This mutation preserves the robust microstructure decomposition of the high-fitness parent while integrating a liquidity-volatility interaction inspired by the exploration pool. By replacing the rigid boolean rank-logic and excessive signal turnover with a smoothed, volatility-dampened composite mechanism, we improve both signal persistence and responsiveness to market regimes.

## Insights used
- [turnover_optimization]
- [mechanism_expansion]
- [strategy_mutation]

## Concrete changes from the parent
1. **Replaced binary boolean logic with a continuous volatility-weighted linear combination.** — Binary gates (GREATER) destroy rank resolution; substituting a weighted combination allows for more granular cross-sectional positioning and improves the Rank IC.
2. **Integrated an abnormal-volume multiplier and volatility-scaling to the price-decomposition signal.** — By scaling the trend component with conviction (abnormal volume) and dampening by current market volatility, the factor prioritizes high-conviction moves while avoiding noisy, regime-unstable periods.
3. **Increased signal smoothing windows to 60-120 days.** — Expanding the lookback duration significantly reduces signal churn (turnover), directly addressing the harmful high-turnover penalty observed in the parent lineage.

