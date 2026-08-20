# Factor `a1ef608a` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`3311ee17`; explore=`64169dbc`; inspirations=`2a91a6ad`, `77157663`

## Why this mutation
I am replacing the noisy, high-turnover multiplicative composite alpha with an additive structure incorporating robust liquidity-based filtering and longer-horizon trend conviction to fix the near-zero RankIC. This design uses Corwin-Schultz spread to filter noise and a 60-day EMA to reduce turnover, directly addressing the signal stability and turnover failures observed in recent lineage.

## Insights used
- [strategy_mutation][harmful][high]
- [turnover_regularization][rigid][high]
- [mechanism_design][beneficial][medium]

## Concrete changes from the parent
1. **Transitioned from multiplicative composite alpha to an additive structure with normalized components.** — Multiplicative interactions can lead to signal nullification if any component is near zero; additive components provide a more robust and predictable signal directionality, helping improve RankIC.
2. **Increased signal smoothing horizon from 10 days to 60 days.** — High turnover (101.2) significantly penalized performance; longer-term smoothing is necessary to stabilize the ranking and meet the 10x turnover target.
3. **Integrated Corwin-Schultz spread estimation to filter for liquidity-based microstructure noise.** — Liquidity-based filtering helps isolate alpha in more robust assets, reducing the impact of noise-dominated, low-liquidity price action.

