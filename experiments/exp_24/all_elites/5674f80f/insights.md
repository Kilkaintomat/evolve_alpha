# Factor `5674f80f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3ce8b796`; explore=`59ee90fc`; inspirations=`aea206d9`, `df91eaf6`

## Why this mutation
I am combining the microstructure components from the high-performing parent with a new Corwin-Schultz spread mechanism and optimized decay windows. This addresses the high turnover penalty by smoothing the signal while improving the information content through structural liquidity proxies.

## Insights used
- [strategy_mutation][harmful][high]: The signal_turnover_ann (48.2) is excessively high, causing a 0.12 turnover penalty.
- [mechanism_expansion][beneficial][medium]: Current components (gap, trend, liquidity) are missing microstructure predictors.
- [policy_bias_optimization][beneficial][low]: The trend consistency factor uses RSQUARE_T/parkinson

## Concrete changes from the parent
1. **Increased DECAYLINEAR smoothing windows from (180, 360) to (252, 504) and introduced Corwin-Schultz spread proxy.** — Expanding the smoothing window directly combats the excessive annual signal turnover (48.2) identified in the metrics. The Corwin-Schultz spread provides a volatility-based liquidity measure that is structurally distinct from pure price momentum, helping capture reversal anomalies.
2. **Replaced tanh-based regime mask with a robust, sign-preserving magnitude dampener using Z-score normalized market returns.** — The previous tanh mask was causing signal inversion during high-volatility regimes. A Z-score-based dampener is more stable and preserves the directional integrity of the signal across varying market regimes.

