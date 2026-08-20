# Factor `e61879da` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`e82c018f`; explore=`62ab329f`; inspirations=`af7c81a8`, `29085994`

## Why this mutation
I am combining the price-volume interplay mechanism from Parent 1 with macro-contextual conditioning using USDRUB, while significantly smoothing the signal to address excessive turnover as identified in the lineage insights. By normalizing the VWAP-price divergence with relative volume and smoothing the output, I aim to improve the information horizon and reduce the turnover regularizer penalty.

## Insights used
- turnover_reduction
- mechanism_design
- strategy_mutation

## Concrete changes from the parent
1. **Constructed a price-volume divergence signal using VWAP-close residual normalized by relative volume.** — This captures institutional flow imbalances more robustly than raw price deltas, reducing noise as noted in the lineage insights.
2. **Integrated macro-conditioning by scaling the signal with the trailing correlation to USDRUB.** — Incorporating exogenous context like USDRUB helps the factor adapt to market-wide volatility regimes, improving beta-neutral performance.
3. **Increased temporal smoothing using DECAYLINEAR on a 63-day horizon.** — This addresses the harmful high-turnover/low-decay-horizon pattern by enforcing persistence in the signal, reducing the turnover penalty.

