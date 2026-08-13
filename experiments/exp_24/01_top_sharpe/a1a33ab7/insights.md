# Factor `a1a33ab7` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`d54947c2`; explore=`b877c6b3`; inspirations=`dfab20f2`, `119e8ec4`

## Why this mutation
I am combining the structure of the Parent 2 (which has high pnl potential but poor turnover control) with the mechanism improvements from the provided insights. By integrating decay-weighted volume and increasing the EMA window, I stabilize the signal and reduce the regularizer penalty, while adding a daily turnover ratio filter to differentiate the mechanism.

## Insights used
- turnover_optimization
- strategy_mutation
- alpha_mechanism

## Concrete changes from the parent
1. **Increased EMA smoothing window from 40 to 80 days.** — This increases signal persistence and directly reduces the annual turnover of the book, improving fitness by lowering the turnover regularizer penalty.
2. **Replaced simple volume mean with a 60-day DECAYLINEAR volume measure.** — Decay-weighting volume provides a more recency-sensitive normalization of liquidity, which better matches the fitness metric's focus on recent regimes.
3. **Added a secondary liquidity filter using daily turnover ratio.** — This helps differentiate the mechanism by penalizing stocks with extreme turnover, which reduces exposure to potential microstructure noise and idiosyncratic churn.

