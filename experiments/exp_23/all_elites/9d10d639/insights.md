# Factor `9d10d639` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d14d5288`; explore=`99a7078b`; inspirations=`fcc75cf5`, `042126ef`

## Why this mutation
The prior mechanism was overly slow and lacked microstructure sensitivity, leading to poor beta-neutral alpha. I introduced a cross-sectional ZSCORE-based abnormal volume component (volume/median_volume_60) to capture liquidity-driven reversals, and reduced the DECAYLINEAR smoothing window to 30 to improve signal responsiveness while maintaining controlled turnover.

## Insights used
- strategy_mutation [beneficial] [high]: The current signal relies on price-VWAP divergence, but beta-neutral performance (b2_net_pnl: -0.3544) is poor. Shift focus by introducing price-volume correlation or overnight-intraday gap decomposition to improve residual alpha.
- turnover_optimization [rigid] [medium]: Factor autocorrelation is 0.977, implying extremely slow turnover. While this lowers transaction costs, the low ICIR (0.053) suggests the signal quality is too low. Reduce DECAYLINEAR to ~40 to increase signal responsiveness.
- strategy_mutation [harmful] [high]: The negative b2_sharpe (-0.634) highlights that the current ranking does not effectively separate winner/loser names in a beta-neutral sense. Introduce a cross-sectional ZSCORE of relative volume (volume/median(volume, 60)) to refine the ranking.

## Concrete changes from the parent
1. **Integrated abnormal volume (relative to 60-bar median) as a cross-sectional ZSCORE component to identify liquidity-driven price reversals.** — Abnormal volume often signals institutional participation or conviction exhaustion. Normalizing volume by its own 60-bar median makes the signal cross-sectionally robust and helps capture liquidity-based anomalies.
2. **Reduced the smoothing window (DECAYLINEAR) from 80 to 30 bars.** — The 80-bar window was excessively slow, failing to respond to market shifts. A 30-bar window provides a better balance between signal responsiveness and turnover cost.

