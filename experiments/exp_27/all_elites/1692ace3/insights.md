# Factor `1692ace3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e79945e3`; explore=`218e119e`; inspirations=`d7fb19ef`, `e883a301`

## Why this mutation
The signal was improved by integrating overnight gap information with macro-liquidity sensitivity, addressing the lack of gap-based sentiment and regime-aware logic. We reduced signal persistence by lowering the decay window and standardized the composite distribution using rank transforms to prevent outlier-driven turnover.

## Insights used
- [mechanism_expansion][beneficial][high]
- [turnover_optimization][harmful][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Incorporated overnight gap information into the composite signal.** — Overnight returns capture distinct information from intraday volume flows. By adding (open/close.shift(1) - 1) into the alpha, we capture structural gaps that often precede persistent overnight sentiment.
2. **Reduced temporal decay window from 25 to 15 bars.** — The previous decay window resulted in excessive persistence and high autocorrelation. A shorter window increases the signal's responsiveness to recent microstructure shifts, helping capture faster-decaying alpha.
3. **Normalized all components of the composite signal using RANK() before combination.** — Summing raw components often leads to scale mismatches and outlier dominance in the B2 book weights. Ranking each component ensures that all factors contribute equally to the final signal, stabilizing the cross-section.

