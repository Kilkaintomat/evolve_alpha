# Factor `77430ee9` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0dadda3e`; explore=`d7afff91`; inspirations=`cf1fd631`, `53e4ac03`

## Why this mutation
This mutation preserves the trend-linearity mechanism while addressing the high turnover and low Sharpe issues identified in the parent. By incorporating a macro-regime gate (USDRUB return) and smoothing the reversal component with a longer lookback, we aim to filter out noise and improve signal persistence.

## Insights used
- strategy_mutation
- threshold_tuning
- policy_bias

## Concrete changes from the parent
1. **Integrated a macro-regime gate using USDRUB returns to condition the trend-following signal.** — Trending signals often fail during regime shifts. Gating the trend signal with the direction of the USDRUB pair helps filter out periods where domestic market trends are driven by exogenous FX shocks, improving the stability of the long-only book.
2. **Increased the reversal component window from 5 to 21 bars and applied a nonlinear transformation.** — Short-term reversals (5d) are high-churn and prone to noise. Extending the lookback to 21 bars captures more persistent mean-reversion, while the tanh transformation dampens outlier impact, reducing turnover costs.

