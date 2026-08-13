# Factor `4f5609bc` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`cd1c53fa`; explore=`62849368`; inspirations=`199b06df`, `f7af19a5`

## Why this mutation
I synthesized the momentum-stabilizing properties of RSI-like structures with volume-price interplay to create a robust, liquidity-aware indicator. By incorporating turnover-weighted adjustments and volume-price correlation, I reduce the style-clone risk while maintaining high information decay resistance.

## Insights used
- [strategy_mutation][harmful][high]: High signal turnover (138.3) significantly penalizes fitness
- [strategy_mutation][beneficial][medium]: Incorporate 'value' or 'volume' normalization to capture better structural anomalies.
- [strategy_mutation][harmful][high]: Current mechanism is a clone-prone RSI-style momentum variant

## Concrete changes from the parent
1. **Integrated liquidity-weighted price-volume interaction by combining volume-normalized returns with relative VWAP-price deviations.** — This reduces reliance on raw price momentum (clone-prone) and introduces microstructure information (volume-price interplay), improving structural differentiation and liquidity filtering.
2. **Implemented adaptive smoothing using DECAYLINEAR to control signal turnover while preserving recent regime responsiveness.** — High turnover was a major fitness penalty; smoothing with a decay weight allows the factor to capture trends without excessive daily churn.

