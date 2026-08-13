# Factor `94dd670d` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`12ee5c23`; explore=`ccd713a0`; inspirations=`c1e1f625`, `216a4d6e`

## Why this mutation
I am combining the structural momentum logic of Parent 1 with the liquidity-filtering and gap-decomposition insights from the provided feedback to improve the signal's information decay and reduce turnover. By introducing a Parkinson-volatility scale and overnight gap analysis, the factor gains structural depth beyond simple price-based momentum.

## Insights used
- turnover_optimization
- strategy_mutation
- new_mechanism

## Concrete changes from the parent
1. **Incorporated overnight/intraday decomposition by calculating the gap (open-prior_close) relative to the intraday move (close-open).** — Gap behavior is a structural alpha source on MOEX that avoids the high-noise intraday reversal patterns, improving the signal horizon.
2. **Introduced a volatility-scaling term using the Parkinson range (high/low) to normalize the influence of high-volatility names.** — Normalizing by range-based volatility prevents high-volatility names from dominating the cross-sectional rank, leading to more stable, higher-quality signals.
3. **Increased lookback windows for momentum components and applied a liquidity filter on daily turnover.** — Longer windows smooth out high-frequency noise, significantly reducing turnover and the associated regularizer penalty.

