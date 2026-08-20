# Factor `f61b95f3` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`2313b27b`; explore=`ccf2ccdc`; inspirations=`62849368`, `d74daba3`

## Why this mutation
I am introducing a beta-neutrality filter to align the signal with the fitness metric and using a longer decay window to address the turnover penalty identified by the lineage. The inclusion of an intraday gap term captures volatility regimes not currently represented, diversifying the mechanism beyond simple VWAP divergence.

## Insights used
- strategy_mutation
- strategy_mutation
- strategy_mutation

## Concrete changes from the parent
1. **Integrated a beta-neutralization step to project the return signal onto the orthogonal complement of the market return.** — Aligns the factor with the beta-residual performance metric, which is the core target for the fitness function.
2. **Expanded the smoothing window from 10-bar DECAYLINEAR to 45-bar DECAYLINEAR and incorporated an overnight return component.** — Addresses the high turnover penalty observed in the parent and utilizes the overnight gap as a distinct, low-correlation signal source.

