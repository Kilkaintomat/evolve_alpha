# Factor `0546b62d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3adc06e7`; explore=`df9d7a7d`; inspirations=`b1dcc58a`, `233d70e0`

## Why this mutation
I am introducing a hybrid microstructure signal that combines price-VWAP divergence with a decay-smoothed overnight gap reversal. This approach stabilizes turnover by using a longer 60-bar decay on the gap component while retaining responsive microstructure friction detection, directly addressing the turnover regularizer penalty identified in the lineage.

## Insights used
- turnover_optimization
- mechanism_expansion
- volatility_filtering

## Concrete changes from the parent
1. **Integrated an overnight gap component with a 60-bar decay window to replace overly fast signals.** — The previous signal was too responsive, leading to excessive turnover. By adding a decay-weighted overnight gap component, we capture overnight information while enforcing signal persistence, which lowers turnover and improves the Martin ratio.
2. **Switched from multiplicative signal combination to robust rank-transformed additive combination.** — Multiplicative signals are prone to outlier sensitivity. Using rank-transformed additive components (rank_gap + rank_vwap_divergence) provides a more robust and uniform cross-sectional signal that is less sensitive to extreme price movements.
3. **Introduced Parkinson-range based volatility normalization for the gap signal.** — Normalizing the gap by the daily high-low range accounts for intraday volatility, ensuring that gap reversals are not just reflections of high price dispersion, which effectively refines the signal-to-noise ratio.

