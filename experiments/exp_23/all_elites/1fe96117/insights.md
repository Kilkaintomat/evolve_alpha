# Factor `1fe96117` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`710e4425`; explore=`d5711b54`; inspirations=`f5630865`, `f45918e1`

## Why this mutation
I am stabilizing the signal by replacing the high-churn overnight gap and noisy power transforms with a more robust rank-based microstructure momentum and a stronger cross-sectional liquidity filter. The mechanism transition focuses on volatility scaling and trend consistency to improve both RankIC stability and the Martin recency ratio, addressing the high turnover and inconsistency noted in the lineage.

## Insights used
- [strategy_mutation][harmful][high]: Turnover is excessive (207.4) relative to the 1.064 fitness. High signal volatility (autocorr 0.274) suggests the signal is too noisy.
- [policy_bias_optimization][fragile][high]: Martin recency (-4.18) indicates poor consistency across time blocks.
- [mechanism_innovation][beneficial][medium]: The liquidity filter (Amihud) is currently linear. Replace with a non-linear transformation or a threshold-based mask to abstain from the lowest-liquidity bucket entirely.

## Concrete changes from the parent
1. **Replaced the noisy gap signal with a rank-based momentum trend consistency filter.** — The overnight gap introduced high-frequency noise that inflated turnover; replacing it with a trend consistency filter forces the signal to prioritize high-conviction regimes, reducing churn.
2. **Implemented a threshold-based liquidity mask instead of linear ranking attenuation.** — Linear ranking still allows signals in illiquid names to leak into the portfolio; a discrete threshold ensures we only trade the most liquid names, improving book stability and reducing transaction costs.
3. **Added a long-term BRENT trend slope to regulate the macro-tilt instead of noisy daily vol.** — Daily FX/Brent volatility is inherently noisy; using a 252-bar slope provides a stable, regime-coherent bias that improves the consistency of the factor across different market cycles.

