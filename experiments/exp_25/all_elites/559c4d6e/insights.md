# Factor `559c4d6e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1d7473c6`; explore=`1a312405`; inspirations=`f7a1ba87`, `90b6f0ab`

## Why this mutation
I am introducing a volatility-scaled gap factor and an Amihud-based liquidity pressure component to replace the rigid additive structure. These changes, paired with an increased EMA window for smoothing, address the high turnover penalty observed in the lineage while diversifying the signal beyond pure microstructure.

## Insights used
- [turnover_optimization] (harmful) (high)
- [mechanism_expansion] (beneficial) (high)
- [strategy_mutation] (beneficial) (medium)

## Concrete changes from the parent
1. **Increased the smoothing EMA window from 25 to 60 bars.** — This increases the signal horizon and reduces the annual turnover of the long-only book, directly mitigating the 0.160 turnover penalty seen in the parent metrics.
2. **Integrated signed volatility scaling to gap factors and added a macro-conditioned component.** — By weighting open-close gaps by 20-bar volatility, we prevent the signal from reacting to noise. Adding a USDRUB-correlation component provides the necessary style diversification requested by the lineage insights.

