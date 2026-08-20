# Factor `2421d9d8` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`9752f129`; explore=`339f4a98`; inspirations=`5c9e672b`, `32f7d33e`

## Why this mutation
I am introducing a relative Amihud illiquidity measure to replace the problematic volume-volatility product, addressing the harmful strategy mutation insight. Additionally, I am increasing the decay window for structural components to combat the rigid information decay horizon and improve stable ranking.

## Insights used
- [strategy_mutation][harmful][high]
- [parameter_tuning][rigid][high]
- [mechanism_design][beneficial][medium]

## Concrete changes from the parent
1. **Replaced liquidity_vol_score (1/(std*val)) with a 60-day relative Amihud illiquidity measure defined as rolling mean of (abs(ret)/vol) normalized by median liquidity.** — The previous measure was biased against active/liquid stocks, penalizing them in the ranking. Amihud provides a more standard proxy for microstructure risk premium, aligning with market-wide liquidity shocks.
2. **Increased the decay window for the final alpha integration from 120 to 180 bars.** — Expanding the decay horizon reduces responsiveness to transient market noise, stabilizing the ranking and curbing the high turnover characteristic of momentum-heavy signals.

