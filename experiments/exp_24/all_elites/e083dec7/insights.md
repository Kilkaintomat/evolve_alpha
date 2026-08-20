# Factor `e083dec7` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`69e21568`; explore=`19b26c59`; inspirations=`1a3ad880`, `545eb70b`

## Why this mutation
Acting on the harmful turnover insights, I am replacing the high-churn linear signal components with a more robust, volatility-dampened mechanism. By introducing a faster realized-volatility filter, I aim to directly address the poor Martin ratio and high drawdown vulnerability observed in the lineage.

## Insights used
- [strategy_mutation][harmful][high]: Turnover is too high (29.1) compared to the sub-10 target for slow signals.
- [strategy_mutation][beneficial][high]: Martin_recency is negative (-1.95), indicating poor drawdown management.

## Concrete changes from the parent
1. **Replaced high-turnover raw signal summation with a volatility-dampened ensemble.** — The original factor had high turnover (29.1) because it relied on raw signals that flipped frequently. By applying a 20-day realized volatility penalty to the signal components before final ranking, we reduce sensitivity to noise-driven price spikes.
2. **Increased DECAYLINEAR smoothing windows.** — By extending windows beyond 240 bars, we enforce a slower, more persistent signal that reduces annual turnover and aligns better with the target slow-signal regime.

