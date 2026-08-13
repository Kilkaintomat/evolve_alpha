# Factor `3d122e9e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e46f4fbc`; explore=`a872e1c4`; inspirations=`da5d1f4b`, `237e0bd3`

## Why this mutation
The factor currently suffers from excessive signal turnover and high style correlation due to reliance on slow residual momentum and gap signals. By replacing the 60-day momentum decay with a faster volume-price divergence (VWAP ratio) and reducing the weight on high-turnover gap signals, we improve signal responsiveness and lower the turnover penalty to stabilize the Martin ratio.

## Insights used
- strategy_mutation: High factor_autocorr_raw (0.946) indicates a very slow signal. While stable, it causes high signal_turnover_ann (51.6). Mutate by increasing the decay rate or adding a faster component to improve responsiveness.
- policy_bias_optimization: The signal_turnover_ann (51.6) is significantly higher than the 10x threshold for ideal turnover regularizers. Decrease weight on high-turnover components like 'gap_alpha' to reduce total turnover.
- strategy_mutation: The factor relies heavily on residual momentum (DECAYLINEAR, 60). This family is saturated. Replace momentum logic with volume-price divergence signals (e.g., VWAP-price ratio) to lower style_max_corr (currently 0.641).

## Concrete changes from the parent
1. **Replaced slow residual momentum with a VWAP-based mean reversion pressure signal.** — Residual momentum at 60 days is a saturated style. VWAP divergence captures short-term microstructure exhaustion, effectively reducing style_max_corr and improving responsiveness.
2. **Reduced weights of high-turnover gap signals and increased the EMA smoothing window.** — Gap signals often trigger high-frequency churn. Lowering their weight and smoothing the final signal significantly reduces signal_turnover_ann, alleviating the regularizer penalty.

