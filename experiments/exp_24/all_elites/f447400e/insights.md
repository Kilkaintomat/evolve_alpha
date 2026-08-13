# Factor `f447400e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7f355a96`; explore=`91914eac`; inspirations=`83d67d60`, `2ee77950`

## Why this mutation
The mutation combines the high-performance core of the parent with a liquidity-aware microstructure signal (Corwin-Schultz) as suggested by the 'mechanism_expansion' insight. By decoupling lookback windows for the beta-neutralization and microstructure components, we reduce signal latency and improve the information horizon.

## Insights used
- mechanism_expansion
- parameter_optimization
- strategy_mutation

## Concrete changes from the parent
1. **Integration of a Corwin-Schultz microstructure spread proxy to capture liquidity friction.** — Adding direct microstructure spread information reduces reliance on pure price momentum and creates a more robust alpha signal. This is a common and proven mechanism for capturing persistent liquidity-based anomalies.
2. **Decoupling of lookback windows for beta-neutralization (40-day) and microstructure estimation (20-day).** — Aligning window lengths with signal-specific decay rates rather than using a uniform 60-day window improves the agility of the signal, helping to address the high autocorrelation/latency issues identified in historical lineage.

