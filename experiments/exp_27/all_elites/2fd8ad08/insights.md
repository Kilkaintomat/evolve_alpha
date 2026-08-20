# Factor `2fd8ad08` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`f35780cf`; explore=`2a281b7a`; inspirations=`d9e84b37`, `6e5e3a56`

## Why this mutation
The prior strategy failed due to rapid signal decay (1-bar horizon) and incorrect IC sign. I replaced the noisy gap-volume-liquidity interaction with a robust Amihud illiquidity proxy and a volatility-term-structure feature (Parkinson range vs. rolling mean), while significantly increasing the temporal smoothing to 126 bars to align with the 126-bar fitness block cycle.

## Insights used
- decay_acceleration
- ic_sign_reversal
- liquidity_interaction

## Concrete changes from the parent
1. **Replaced the brittle gap-volume interaction with a robust Amihud-style illiquidity proxy (return/value) and Parkinson range volatility term structure.** — Standardized microstructure features like Amihud illiquidity are more reliable than ad-hoc volume ratios; Parkinson range captures volatility regimes which helps in filtering noise during high-stress periods.
2. **Increased EMA smoothing span from 90 to 126 bars and inverted the signal sign.** — Expanding the EMA to 126 bars aligns the signal horizon with the 126-bar fitness block, reducing turnover and noise. Inverting the sign addresses the negative IC observed in the parent.

