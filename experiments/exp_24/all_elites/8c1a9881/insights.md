# Factor `8c1a9881` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d491f6d2`; explore=`6b40ef92`; inspirations=`8ee0e312`, `4582ead2`

## Why this mutation
I am incorporating a residual momentum component to isolate stock-specific alpha from market dependence and replacing the static ZSCORE with a more robust cross-sectional SCALE to manage outliers. I have also increased the EMA smoothing window to 252 bars to address the high signal turnover and align with the long-term information decay horizon.

## Insights used
- [strategy_mutation][beneficial][high]: High turnover (37.7) penalizes fitness. Factor autocorrelation is 0.86, missing the 0.9 target. Increase the EMA window in the final synthesis stage from 120 to 252 to improve stability.
- [strategy_mutation][beneficial][high]: The current mom_weighted uses a simple 60-day return. Introduce a residualized momentum component by subtracting the market return dependency (REGBETA) to isolate stock-specific alpha.
- [policy_bias_optimization][beneficial][medium]: The factor relies on ZSCORE, which can be sensitive to outliers. Use QUANTILE-normalized ranking (or SCALE) to handle cross-sectional distribution fat tails more effectively.

## Concrete changes from the parent
1. **Replaced ZSCORE with cross-sectional SCALE for outlier handling.** — SCALE normalizes the distribution more robustly than ZSCORE, preventing outliers from dominating the cross-sectional ranking.
2. **Integrated REGBETA-based residualization into the momentum component.** — Isolating idiosyncratic momentum from market-wide returns surfaces stock-specific alpha, improving the signal's information content.
3. **Increased EMA persistence window to 252 bars.** — Extending the smoothing window significantly reduces signal churn and turnover, lowering the turnover regularizer penalty.

