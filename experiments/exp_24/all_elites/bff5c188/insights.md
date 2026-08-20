# Factor `bff5c188` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`61c9ee8e`; explore=`3e9ffc0c`; inspirations=`bf364aff`, `549f42c9`

## Why this mutation
The current alpha suffers from excessive turnover due to volatile gap signals and aggressive regime masks; I am stabilizing it by increasing decay windows and replacing the sensitive Tanh mask with a more robust, clipped interaction, directly addressing the turnover and Martin ratio flaws.

## Insights used
- [strategy_mutation][harmful][high]: Turnover is excessive (51.5) compared to target (<10). The DECAYLINEAR(120/30) and regime_mask multiplication cause rapid signal flipping. Increase DECAYLINEAR windows to 200/60 for stability.
- [policy_bias][fragile][medium]: The regime_mask uses Tanh on EMA differences, potentially saturating to +/-1.0 and causing abrupt sign flips in the cross-section. Use a more gradual scaling function or smaller coefficient.
- [strategy_mutation][beneficial][high]: The Martin ratio (-4.55) indicates inconsistent performance across time. Introduce a 252-day lookback volatility-adjusted weighting for the trailing components to prioritize consistent regimes over the whole history.

## Concrete changes from the parent
1. **Increased decay windows in DECAYLINEAR from (120, 30) to (200, 60) to suppress high-frequency signal churn.** — Longer decay windows enforce signal persistence, reducing turnover and improving the RankICIR by filtering out noise-driven microstructure reversals.
2. **Replaced Tanh-based regime masking with a linear, clipped regime_mask using a smaller scaling coefficient (1.5).** — Linear scaling with clipping prevents saturation-induced signal flipping at extremes, providing a smoother participation profile during macro transitions.
3. **Added a 252-day volatility-adjusted weight (via TS_STD inverse) to the trend component.** — Normalizing by long-term volatility ensures that only paths with consistent, high-conviction trends contribute to the alpha, improving the Martin ratio and risk-adjusted return.

