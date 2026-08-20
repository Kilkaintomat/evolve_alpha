# Factor `2fc589b2` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`12ee5c23`; explore=`c1e1f625`; inspirations=`a3b654bd`, `216a4d6e`

## Why this mutation
I am synthesizing the structural stability of the TS_RANK momentum approach from Parent 2 with a new multidimensional mechanism: price-volume liquidity filtering and volatility normalization. This reduces the reliance on raw closing prices (avoiding saturation) and integrates the liquidity-pressure insights gathered from the program's poor B2 performance.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_innovation][neutral][high]
- [policy_bias_optimization][fragile][medium]

## Concrete changes from the parent
1. **Integrated an Amihud-style liquidity pressure measure by normalizing price rank with daily turnover.** — High turnover names often exhibit different price sensitivity; weighting the rank by liquidity (1 / turnover) forces the factor to prefer stable, liquid names, reducing the negative B2 PnL seen in Parent 1.
2. **Implemented volatility-aware scaling using a normalized range metric.** — Normalizing the factor by trailing volatility (TS_STD of returns) dampens the impact of extreme price movements, which previously inflated MDD and harmed the Martin ratio.

