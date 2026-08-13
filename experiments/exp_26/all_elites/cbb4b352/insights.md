# Factor `cbb4b352` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5b023ca6`; explore=`07a3beba`; inspirations=`d72c9034`, `908c3363`

## Why this mutation
I am introducing a volatility-adjusted microstructure measure (Amihud-like) combined with a non-linear turnover weight to improve information capture while preserving the successful turnover-reduction strategies identified in the lineage. By decoupling the overnight gap component and conditioning it on market regimes via USDRUB trends, I aim to address the identified performance inconsistency.

## Insights used
- mechanism_innovation
- turnover_reduction
- strategy_mutation

## Concrete changes from the parent
1. **Introduced a volatility-adjusted microstructure liquidity measure as an alpha component.** — Existing signals are style-crowded; incorporating microstructure frictions like the Amihud-style ratio captures latent information about order flow and liquidity that simple momentum omits.
2. **Implemented non-linear scaling of volume-based factors using SIGNEDPOWER.** — High-conviction liquidity spikes are often non-linearly predictive; applying SIGNEDPOWER increases the influence of these regime-shifting events relative to noise.
3. **Adjusted EMA smoothing windows to 120 and added a regime-switching filter.** — The 40-day signal identified in lineage was still too noisy. Increasing the span to 120 and conditioning on macro trends improves the recency/consistency balance and lowers transaction costs.

