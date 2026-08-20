# Factor `fb790d99` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`f7f7e417`; explore=`387ab1af`; inspirations=`9739acdd`, `941b0ff6`

## Why this mutation
I synthesized a volatility-normalized price-volume interaction mechanism by combining the volatility-aware logic from Parent 1 with the cross-sectional smoothing approach suggested by the count-of-days concept in Parent 2. By implementing a VWAP-close deviation normalized by price range, the factor gains structural robustness and reduces turnover while better capturing information in recent regimes.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanism_expansion][beneficial][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Implemented a normalized VWAP-close price deviation factor smoothed via DECAYLINEAR to improve information horizon.** — Replacing a raw count-based signal with a continuous price-volume interaction reduces style correlation and provides a smoother signal, which helps in controlling annual turnover.
2. **Scaled the signal using a Parkinson-range volatility estimate to dynamically suppress high-volatility regimes.** — Volatility-based scaling improves risk-adjusted returns (Martin ratio) by reducing weights when price ranges are erratic and low-confidence.

