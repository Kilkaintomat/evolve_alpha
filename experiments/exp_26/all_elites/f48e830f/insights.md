# Factor `f48e830f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f2eadeff`; explore=`75ddeeb0`; inspirations=`8f6d4011`, `3abe0cd2`

## Why this mutation
I have enhanced the alpha stability by replacing the static macro-gate with a dynamic one that interacts with stock-specific beta sensitivity, and introduced a liquidity-weighted Amihud gate to reduce microstructure noise. These changes address the high style correlation and excessive turnover while improving return consistency.

## Insights used
- [style_diversification][beneficial][high]
- [turnover_optimization][beneficial][medium]
- [mechanism_mutation][beneficial][high]
- [performance_bottleneck][fragile][high]

## Concrete changes from the parent
1. **Replaced the static macro-gate with a dynamic interaction: multiply the macro-gate by a 60-day correlation between the stock beta and USDRUB changes.** — By making the macro filter stock-specific rather than global, the model isolates names that are genuinely regime-sensitive, reducing style overlap and improving consistency across regimes.
2. **Implemented a rolling cross-sectional normalization (20-day window) instead of global ZSCORE.** — Local adaptation to market volatility regimes helps stabilize rankings in volatile periods, directly improving the Martin_recency metric.
3. **Introduced an Amihud-style liquidity impact measure as a primary filter, replacing Parkinson range vol.** — Focusing on microstructure frictions provides a cleaner, less crowded signal than pure volatility-based gates, helping to lower style correlation.

