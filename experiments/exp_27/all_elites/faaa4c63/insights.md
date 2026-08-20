# Factor `faaa4c63` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`def4d358`; explore=`b3d8170a`; inspirations=`6ce2197e`, `9da0a560`

## Why this mutation
The signal was improved by incorporating volatility-adjusted VWAP pressure to stabilize microstructure signals and reducing turnover by implementing a faster, adaptive decay mechanism. These modifications address the identified rigidity in volume normalization and signal persistence while preserving the proven VWAP-gap interplay.

## Insights used
- [strategy_mutation][harmful][high]: Current signal uses a raw volume-based denominator (1 + 0.1*vol) which is prone to scaling issues.
- [parameter_tuning][rigid][high]: The signal_turnover_ann (33.5) is significantly higher than the 10x threshold for slow signals.
- [microstructure_logic][beneficial][medium]: The price_pressure (c/vwap - 1) is a strong signal. Consider adding a volatility-adjusted version.

## Concrete changes from the parent
1. **Implemented volatility-adjusted VWAP pressure by dividing the price-VWAP deviation by a 20-bar rolling standard deviation.** — Normalizing by local volatility helps differentiate meaningful price deviations from random noise, improving the rank correlation of the signal during high-volatility regimes.
2. **Replaced fixed 60-bar DECAYLINEAR with a faster 20-bar smoothing profile and used RANK(volume) for liquidity normalization.** — Reducing the smoothing window lowers the signal turnover penalty, while RANK-based volume normalization ensures robust performance across liquidity regimes compared to raw volume scaling.

