# Factor `4de21571` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8d1469c7`; explore=`62dbe167`; inspirations=`8245d43b`, `9356c710`

## Why this mutation
I am introducing a liquidity-aware microstructure signal based on Corwin-Schultz spread proxy to replace the noisy VWAP spread, thereby improving signal quality. I am also implementing a tanh-based continuous regime filter for FX sensitivity and a DECAYLINEAR smoother to drastically minimize turnover while keeping responsiveness.

## Insights used
- [strategy_mutation][beneficial][high]
- [regime_adaptation][fragile][medium]
- [mechanism_expansion][beneficial][high]

## Concrete changes from the parent
1. **Replaced discrete regime filter with a tanh-based continuous macro-modulator; specifically tanh(10 * trend).** — Binary thresholds for FX trends create sharp signal flips that increase turnover. A continuous tanh function provides smooth modulation, suppressing long exposure proportionally to the strength of undesired FX trends.
2. **Incorporated Corwin-Schultz-inspired liquidity proxy (low/high ratio) to replace simple price-volume pressure.** — Bid-ask spreads widened by microstructure friction are a more persistent signal of liquidity imbalance than simple price deviations, which often contain high-frequency noise.
3. **Switched from EMA to DECAYLINEAR for signal smoothing to control turnover.** — DECAYLINEAR gives more weight to recent observations while providing a robust decay profile, which is essential to reduce the churn that currently penalizes the factor's fitness.

