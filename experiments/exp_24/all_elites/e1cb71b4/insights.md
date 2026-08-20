# Factor `e1cb71b4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`aea206d9`; explore=`3ce8b796`; inspirations=`313c3791`, `df91eaf6`

## Why this mutation
The signal historically suffered from excessive smoothing and rigid volatility penalties, stagnating fitness and coverage. I have reduced the DECAYLINEAR windows to improve agility (reducing lag) and replaced the aggressive SIGNEDPOWER volatility scaling with a more moderate approach, while introducing a Corwin-Schultz spread proxy to enhance microstructure-driven alpha.

## Insights used
- The signal uses extremely long DECAYLINEAR windows (360/720) to reach an autocorr of 0.907. This excessive smoothing creates lag, hurting martin_recency (-4.6) and MDD (0.47). Reduce windows to 60-120 to improve agility.
- SIGNEDPOWER(std, 1.5) on volatility adjustment is too aggressive, potentially leading to low coverage (0.658). Lower the exponent to 1.0 or use a capped ZSCORE to retain more liquid names.
- Current liquidity conditioning relies on 20-day turnover. Incorporate a Corwin-Schultz spread proxy using high/low price ratios to detect liquidity-stressed names, improving performance during high-volatility regimes.

## Concrete changes from the parent
1. **Reduced smoothing window and softened volatility dampening.** — Decreasing DECAYLINEAR windows from 720 to 120 directly addresses signal lag. Replacing SIGNEDPOWER(1.5) with a milder ZSCORE-based volatility adjustment preserves coverage by not over-penalizing volatile names.
2. **Integrated Corwin-Schultz micro-structure spread proxy.** — Adding a Corwin-Schultz spread estimator (daily high/low price ratios) captures implicit liquidity costs, enhancing alpha generation in regimes where volume-only signals (abnormal turnover) fail.

