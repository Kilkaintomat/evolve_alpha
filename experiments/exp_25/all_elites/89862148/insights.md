# Factor `89862148` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`cdcd9f3e`; explore=`67fb8e92`; inspirations=`4fa38f87`, `d59bed17`

## Why this mutation
I introduced a dual-decay signal mechanism to address the high turnover identified in Parent 2 while preserving the predictive power of the price-VWAP divergence. By splitting the signal into a fast-alpha component and a trend-persistence component, I can better control churn, directly targeting the turnover regularizer and improving the Martin ratio.

## Insights used
- turnover_optimization
- mechanism_expansion
- strategy_mutation

## Concrete changes from the parent
1. **Implemented a dual-decay mechanism combining a short-term alpha signal with a long-term persistence factor.** — High turnover in the parent was driven by a single 60-day decay. By introducing a faster 5-day decay component, we capture immediate reversals, while the slower component anchors the signal to suppress noise-induced churn.
2. **Integrated abnormal turnover as a scaling factor for the price-pressure signal.** — Using volume-weighted pressure (Close-VWAP scaled by volume/median volume) provides a structural proxy for liquidity-driven execution pressure, which is a more robust signal than price divergence alone.

