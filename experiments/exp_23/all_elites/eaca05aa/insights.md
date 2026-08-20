# Factor `eaca05aa` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`1701fb9a`; explore=`fac46289`; inspirations=`0820604b`, `1bcb8367`

## Why this mutation
The current model suffers from high turnover and signal volatility. By increasing the EMA smoothing window and replacing additive penalties with multiplicative regime gating, I aim to stabilize the signal and reduce churn, addressing the 'beneficial' strategy insights.

## Insights used
- High factor_autocorr_raw (0.95) and signal_turnover_ann (59.3) suggest the strategy is too reactive. Reduce EMA window or use a more persistent liquidity filter to lower turnover and improve turnover-adjusted fitness.
- The regime_gate uses a Parkinson proxy which is currently additive. Replace it with a multiplicative volatility-adjustment that penalizes high-volatility environments more aggressively to stabilize returns during market stress.
- The Corwin-Schultz spread estimator is currently used as a raw penalty. Convert this to a cross-sectional quantile-based penalty to prevent extreme outliers from biasing the total signal ranking.

## Concrete changes from the parent
1. **Transitioned from additive to multiplicative regime gating and replaced raw penalty terms with cross-sectional quantiles.** — Multiplicative gating ensures that volatility-sensitive scaling directly modulates the core signal amplitude rather than shifting its mean, while quantile penalties prevent extreme microstructure proxies from distorting signal ranks; both generalize well across market regimes.
2. **Increased the final EMA smoothing length to 20 bars to match low-churn signal requirements.** — A longer smoothing window filters out high-frequency noise and reduces signal turnover, which is critical for meeting the turnover-regularized fitness objectives without sacrificing predictive rank-correlation.

