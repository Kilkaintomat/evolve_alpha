# Factor `4fa38f87` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c3c2984d`; explore=`f8ea28df`; inspirations=`6788978b`, `ac15bc39`

## Why this mutation
This factor replaces high-turnover price-recency logic with a more stable, microstructure-based signal using the Parkinson range volatility normalized by price. I introduced a time-series decay component to further dampen signal churn and align the factor with the target turnover profile, addressing the high-turnover penalty observed in the lineage.

## Insights used
- [mechanism_expansion][beneficial][high]
- [turnover_optimization][rigid][medium]
- [signal_decorrelation][beneficial][medium]

## Concrete changes from the parent
1. **Replaced price-recency IMAX with Parkinson-range volatility (High-Low / Close).** — Parkinson volatility captures intraday price range dynamics, which better represent microstructure stress and liquidity than raw price recency, leading to more robust alpha generation.
2. **Applied DECAYLINEAR smoothing with a 60-bar window.** — Heavy smoothing reduces the signal-to-noise ratio and forces the strategy to capture persistent structural alpha, significantly lowering turnover and the associated penalty.

