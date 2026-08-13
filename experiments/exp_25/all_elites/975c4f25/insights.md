# Factor `975c4f25` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`73af7c4d`; explore=`f6f86f7b`; inspirations=`573354cd`, `6d7a8606`

## Why this mutation
I am introducing a macro-conditioned tilt using the USDRUB trend to capture regime-awareness, while simultaneously reducing the decay window to improve responsiveness and reduce turnover. This balances the stable long-term microstructure components with a dynamic regime filter to address the low RankIC observed in the lineage.

## Insights used
- [strategy_mutation][harmful][high]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Reduced the DECAYLINEAR smoothing window from 250 to 90 bars.** — High autocorrelation (0.995) in the parent indicated excessive persistence; a tighter window improves responsiveness to microstructure shifts while still keeping turnover within acceptable bounds for a long-only book.
2. **Integrated a macro-conditioned tilt by multiplying the alpha by the 60-day trend of USDRUB.** — The current alpha lacked regime-awareness, resulting in poor RankIC. Using USDRUB as a trend-following filter dynamically adjusts exposure to market regimes, which often exhibit sensitivity to FX volatility in the MOEX universe.

