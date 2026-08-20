# Factor `d934d2dc` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7db99463`; explore=`01f5feb0`; inspirations=`c5f5d208`, `710e4425`

## Why this mutation
The signal was improved by incorporating dividend-seasonality to address the saturation of momentum signals, and by replacing the noise-sensitive ZSCORE with a more robust WINZORIZE-like RANK operation to stabilize rank-based long-only book weights. This approach preserves the successful macro-volatility regime adjustment while diversifying the alpha source.

## Insights used
- strategy_mutation
- policy_bias_optimization
- strategy_mutation

## Concrete changes from the parent
1. **Introduced a 252-day lagged dividend yield as an additive alpha component to capture dividend-seasonality habits.** — Residual momentum signals are often saturated; adding dividend yield, which is structurally tied to firm-specific value, provides an independent alpha source that improves diversification.
2. **Replaced ZSCORE normalization with a RANK-based cross-sectional mapping.** — ZSCORE was inflating volatility in low-liquidity names; RANK ensures a uniform cross-sectional distribution, which is critical for maintaining stable weights in a long-only book.

