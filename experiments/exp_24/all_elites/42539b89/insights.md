# Factor `42539b89` — how the LLM arrived at it

**Mutation archetype:** Approach Synthesis

**Parents:** exploit=`2313b27b`; explore=`199b06df`; inspirations=`62849368`, `d74daba3`

## Why this mutation
This mutation synthesizes the robust range-based mean reversion mechanism with volume-price interplay and adaptive risk management. By introducing a VWAP-based intraday pressure term and normalizing the signal with volatility/liquidity measures, we aim to lower the style correlation while preserving the high-quality signal persistence of the parent.

## Insights used
- mechanism_diversification
- signal_scaling_bias
- risk_management

## Concrete changes from the parent
1. **Incorporated a VWAP-to-midpoint pressure term to identify intraday order-flow imbalance.** — Comparing VWAP to the high-low midpoint reveals if trades are executed at premiums or discounts relative to the day's average, signaling institutional accumulation or distribution.
2. **Added downside-risk-aware volatility scaling using a composite of standard deviation and negative return variance.** — Standard volatility scaling fails during regime shifts; incorporating return asymmetry ensures that signal intensity is dampened during market stress, improving the drawdown consistency measured by Martin ratio.
3. **Applied a DECAYLINEAR smoothing filter to prioritize recent market states.** — DECAYLINEAR allows the model to adjust rapidly to recent regime changes while maintaining sufficient smoothing to curb the high turnover observed in previous configurations.

