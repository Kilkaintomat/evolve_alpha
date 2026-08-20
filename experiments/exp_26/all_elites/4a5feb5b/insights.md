# Factor `4a5feb5b` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`41babfed`; explore=`f837b192`; inspirations=`64f9e0b9`, `be57091b`

## Why this mutation
I integrated a gap-return component to capture overnight information diffusion, which is currently unexploited. Simultaneously, I increased the EMA smoothing span to reduce high signal turnover and improve performance consistency across market regimes.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_expansion][beneficial][medium]

## Concrete changes from the parent
1. **Integrated an overnight-intraday gap decomposition into the momentum signal, capturing overnight information leakage.** — Overnight price moves often contain unique, non-trending information compared to intraday trends. Incorporating this component diversifies the alpha source and improves the Rank IC.
2. **Increased the primary smoothing window from 60 to 120 bars.** — The high signal turnover (120+) penalized the fitness function significantly. Increasing the persistence of the signal reduces churn and lowers the turnover regularizer cost, improving overall net performance.

