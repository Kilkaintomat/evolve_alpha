# Factor `a35c04a7` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e7ca59a4`; explore=`b7dfa499`; inspirations=`bfa5593a`, `7db9a610`

## Why this mutation
The refined strategy addresses high turnover and inconsistent recency by incorporating a volume-price divergence correlation and a trend-consistency filter. By replacing static momentum with a volume-aware interplay, we target structural inefficiencies that are less correlated with standard momentum anchors.

## Insights used
- [turnover_reduction]
- [机制_innovation]
- [strategy_mutation]

## Concrete changes from the parent
1. **Introduced a 20-day volume-price correlation signal to measure institutional conviction.** — Volume-price interplay is a robust indicator of institutional flow that captures information diffusion better than raw price ratios, directly addressing the need for non-momentum mechanisms.
2. **Replaced the 252-day momentum component with a trend-consistency filter (TS_SUM of the sign of returns).** — Simple momentum is prone to style-crowding; a consistency filter ensures that the trend is persistent rather than driven by a few volatile days, improving Martin_recency.
3. **Implemented sigmoid scaling for the macro-regime filter to prevent noise amplification.** — Static inverse-volatility scaling is fragile to regime extremes; a bounded sigmoid normalization stabilizes signals during calm market periods, protecting fitness from noise.

