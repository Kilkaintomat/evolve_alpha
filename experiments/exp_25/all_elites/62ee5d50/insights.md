# Factor `62ee5d50` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`32f7d33e`; explore=`339f4a98`; inspirations=`5c9e672b`, `baf33e48`

## Why this mutation
I am introducing a multi-component mechanism that balances microstructure frictions (Amihud-based illiquidity proxy) with a trend-following anchor to address low RankIC and high turnover challenges observed in the lineage. By combining a volatility-adjusted momentum signal with a macro-regime interaction term, the factor creates a robust, stable ranking that addresses the identified harmful patterns of high turnover and low information horizon.

## Insights used
- [strategy_mutation][harmful][high]
- [mechanism_expansion][beneficial][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Integrated a relative Amihud illiquidity measure to capture microstructure frictions, replacing raw volume-based metrics.** — This replaces the noisy volume-only scaling with a more informative liquidity proxy, which helps the factor avoid illiquid traps and improves cross-sectional stability.
2. **Added a multi-day momentum component conditioned by a macro-regime interaction (USDRUB correlation).** — This improves the signal's information horizon and aligns the ranking with broader market regime shifts, addressing the low RankIC and helping the factor persist across different market phases.

