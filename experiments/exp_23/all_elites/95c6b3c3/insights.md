# Factor `95c6b3c3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`344fed6a`; explore=`3a7e6b39`; inspirations=`d73067c4`, `b0ef07e3`

## Why this mutation
I integrated a sign-consistency filter to improve momentum stability and applied a non-linear sigmoid transform to the microstructure penalty to reduce over-penalization of illiquid names. These changes directly address the identified high turnover and negative recency metrics observed in recent generations.

## Insights used
- [strategy_mutation][beneficial][medium]: Momentum strength is currently gated by RSQUARE_T. To improve stability, incorporate a 'sign consistency' filter using the number of positive returns over the 60-bar window as a secondary confidence weight.
- [threshold_tuning][rigid][medium]: The spread_proxy (spread/median_val) is currently a penalty (-0.2 * RANK). Since it captures microstructure costs, use a non-linear sigmoid transform instead of simple RANK to penalize only the most illiquid/costly stocks.

## Concrete changes from the parent
1. **Added a sign consistency filter for momentum using a rolling count of positive returns.** — By weighting momentum strength by the consistency of returns (positive count / window), we filter out trends driven by few outlier days, improving signal quality and persistence.
2. **Replaced linear RANK penalty of microstructure spread with a non-linear sigmoid function.** — A static RANK penalty indiscriminately treats all spreads as negative. The sigmoid function allows for a threshold-based cost penalty that only triggers for extreme microstructure costs, preserving alpha in moderate-cost regimes.

