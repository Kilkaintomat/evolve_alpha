# Factor `2db3882c` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`232e72b3`; explore=`2f11b1b9`; inspirations=`3f7be14a`, `dca1d967`

## Why this mutation
The original trend-following slope factor was highly correlated with established momentum (style_max_corr=0.964) and suffered from high turnover costs. I replaced the price slope mechanism with a microstructure-based signal using Parkinson range volatility normalized by turnover, which captures liquidity-driven risk-premia and reduces style correlation.

## Insights used
- [strategy_mutation][harmful][high]
- [mechanism_design][beneficial][high]
- [policy_bias][fragile][medium]

## Concrete changes from the parent
1. **Replaced price-slope trend factor with a microstructure-efficiency signal using Parkinson volatility normalized by turnover.** — Moving from a momentum-based trend factor (which is highly crowded) to a microstructure-based factor (Parkinson Vol / Turnover) allows the model to capture liquidity risk premiums and reduces the correlation with existing momentum styles.
2. **Introduced turnover-ratio scaling to the volatility signal.** — Normalizing volatility by turnover identifies stocks where price dispersion is anomalously high relative to liquidity, signaling potential microstructure frictions or mispricing that is less sensitive to market-wide trend regime shifts.

