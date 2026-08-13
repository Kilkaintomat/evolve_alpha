# Factor `e921859b` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`5674f80f`; explore=`23b2a05d`; inspirations=`82651b54`, `83dd1329`

## Why this mutation
I have stabilized the turnover by significantly extending the EMA smoothing window to 360 bars and incorporated a daily liquidity-interaction term (Amihud-based) to refine the cross-sectional ranking. These changes directly address the identified high-turnover penalty while maintaining the microstructure-based alpha that historically improved the PnL.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_introduction][beneficial][medium]

## Concrete changes from the parent
1. **Increased signal smoothing horizon using EMA with a 360-bar window to reduce rank churn.** — High turnover metrics (193.2) were severely penalizing the total fitness; a longer EMA window acts as a low-pass filter to prioritize persistent signals over noise.
2. **Integrated an Amihud illiquidity interaction term into the raw signal calculation.** — Amihud captures cost-of-execution risk. By scaling the signal by (1 + Amihud), we penalize stocks with high price impact for their size, favoring more efficient execution candidates.

