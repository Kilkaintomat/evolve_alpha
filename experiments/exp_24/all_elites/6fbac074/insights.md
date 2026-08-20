# Factor `6fbac074` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`387ab1af`; explore=`13b112e6`; inspirations=`9739acdd`, `07a0c0bb`

## Why this mutation
I am synthesizing the high-alpha potential of volume-price intraday pressure from Parent 2 with the smoothing and regime-filtering stability requested by the insights. By replacing the noisy instantaneous pressure with a volume-weighted decay-smoothed measure and adding a beta-neutral perspective, we address both the high turnover penalty and the poor idiosyncratic performance observed in the parents.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanism_expansion][beneficial][medium]
- [strategy_mutation][fragile][medium]

## Concrete changes from the parent
1. **Implemented a volume-weighted intraday price pressure signal smoothed with DECAYLINEAR to improve information horizon.** — The original Parent 2 was too reactive. Smoothing the pressure signal with a linear decay operator preserves the directional intent while reducing high-frequency noise and the resulting turnover penalty.
2. **Introduced a regime-aware term using market return residualization.** — By subtracting beta-residual components, we force the factor to focus on idiosyncratic stock price movement, addressing the poor B2 book performance noted in the lineage.

