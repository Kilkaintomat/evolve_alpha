# Factor `f6836517` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`2eb46201`; explore=`41b07439`; inspirations=`d5fe04cf`, `8a443589`

## Why this mutation
I am shifting the signal construction to prioritize stable, volume-normalized momentum while incorporating a mean-reversion penalty to mitigate the high volatility observed in parents. By increasing the decay window to 60 bars, I directly address the turnover penalty insight, and by replacing raw residual z-scoring with rank-based normalization, I reduce sensitivity to outliers.

## Insights used
- Factor is too slow (autocorr 0.988). DECAYLINEAR(126) forces extreme inertia, causing high drawdown (0.51). Reduce smoothing window to ~20-40 to capture faster regime shifts and improve Martin ratio.
- Signal turnover is 57.0, causing a heavy fitness penalty. Current DECAYLINEAR(20) is too responsive. Increase decay window to 60-100 bars to reduce churn and stabilize the ranking.
- The residual component uses ZSCORE(residual). Replace this with a cross-sectional rank of the residuals to neutralize outlier impacts from beta estimation errors.

## Concrete changes from the parent
1. **Increased temporal smoothing window from 20 to 60 bars using DECAYLINEAR to lower annual signal turnover and reduce the turnover regularizer penalty.** — High turnover (57.0) was severely impacting fitness. Extending the smoothing window stabilizes the ranking and ensures signals persist through the T+1 execution lag.
2. **Replaced ZSCORE(residual) with RANK(residual) in the composite signal construction to limit outlier influence.** — Beta estimation can produce extreme residual values during market shocks. Ranking ensures these outliers do not dominate the composite alpha, leading to more robust cross-sectional ordering.
3. **Integrated an inverse short-term trend penalty (mean-reversion) to the momentum signal to capture price discovery frictions.** — Pure momentum often overshoots. Adding a small mean-reversion component balances the drift and helps manage drawdown periods observed in parent programs.

