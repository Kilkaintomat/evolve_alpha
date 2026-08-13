# Factor `f7a1ba87` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`b35d0c0c`; explore=`c15cc58a`; inspirations=`0546b62d`, `e44ff79b`

## Why this mutation
I am introducing a non-linear interaction between liquidity pressure and USDRUB momentum to address the low rank_ic observed in the current parent. By incorporating a short-term reversal component and Z-score normalization for the volume denominator, I aim to stabilize the signal and improve information capture while maintaining a manageable turnover profile.

## Insights used
- [strategy_mutation][beneficial][high]: The current alpha uses a multiplicative rank combination (RANK(liquidity) * RANK(macro)). This interaction is sensitive to sign flips. Consider using Z-score arithmetic or a non-linear combination to improve IC stability.
- [strategy_mutation][beneficial][medium]: Adding a short-term reversal component (e.g., 5-day return delta) to the liquidity proxy can improve the low rank_ic (0.0073).
- [policy_optimization][rigid][high]: The 60-bar DECAYLINEAR smoothing results in an autocorr of 0.999. While this minimizes turnover costs, it drastically limits signal responsiveness. Reduce the window to 20-30 bars to increase alpha capture.

## Concrete changes from the parent
1. **Replaced multiplicative ranking with additive Z-score combination and integrated a 5-day return reversal component.** — Multiplicative rank combinations are prone to sign-flip sensitivity; additive Z-score combinations provide more stable signals. Integrating a short-term reversal component captures mean-reversion dynamics that were previously ignored.
2. **Reduced smoothing window from 60 to 25 bars.** — A 60-bar window induced excessive signal lag (autocorr 0.999). A 25-bar window balances responsiveness (alpha capture) and cost (turnover penalty).

