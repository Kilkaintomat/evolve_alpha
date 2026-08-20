# Factor `2ea89340` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`f34ac6b2`; explore=`339eab03`; inspirations=`2f52a0ce`, `0b32c614`

## Why this mutation
I am combining the microstructure signal from the second parent with a refined, faster-adapting market-regime conditioner to address the sluggishness noted in the lineage while maintaining the proven risk-premium structure. This balanced approach targets improved rank_icir_recency by replacing a 252-bar trend with a more responsive 60-bar relative-strength indicator.

## Insights used
- [strategy_mutation][harmful][high]: The 252-bar market trend sign multiplier is too sluggish. It yields an autocorrelation of 0.948, indicating the factor is too slow to adapt to changing volatility regimes.
- [strategy_mutation][beneficial][high]: Replace the simple market trend sign with a relative strength indicator (e.g., price vs. 200-day moving average) to improve sensitivity to short-term regime shifts.
- [strategy_mutation][beneficial][high]: The factor currently neglects overnight price gaps (Close-to-Open). Incorporating a gap-based reversal component could improve the rank_ic (currently 0.0114) significantly.

## Concrete changes from the parent
1. **Replaced the sluggish 252-bar market trend conditioner with a 60-bar relative strength signal (price vs. 60-bar moving average).** — The 252-bar window was identified as a harmful, sluggish factor causing high autocorrelation and delayed regime detection. A shorter 60-bar window improves responsiveness to current volatility regimes while preserving the directional conditioning.
2. **Added an overnight reversal component (log(open/close_prev)) to the microstructure signal.** — Overnight gaps often contain idiosyncratic reversals that the existing microstructure signals miss. Adding this component increases the rank IC by capturing session-start mean reversion.

