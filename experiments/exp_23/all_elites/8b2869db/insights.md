# Factor `8b2869db` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`57ad5356`; explore=`95bbed5a`; inspirations=`154f88b9`, `9c95a0e5`

## Why this mutation
I synthesized the open-close gap mechanism from Parent 2 with a liquidity-conditioned normalization using volume turnover. By replacing static TS_CORR with an EWMA-smoothed decay, I reduced the high turnover penalty and improved signal persistence.

## Insights used
- [turnover_reduction][harmful][high]
- [mechanism_expansion][neutral][high]
- [performance_optimization][beneficial][medium]

## Concrete changes from the parent
1. **Replaced the static open-close gap with a liquidity-normalized version using trading turnover.** — Normalizing by turnover filters out noise from illiquid assets, ensuring the signal focuses on high-conviction price moves, which is crucial for reducing turnover and improving RankIC.
2. **Integrated DECAYLINEAR to smooth the factor output.** — Applying a structural decay operator stabilizes the ranking and reduces churn, which directly addresses the high turnover penalty observed in the parent.

