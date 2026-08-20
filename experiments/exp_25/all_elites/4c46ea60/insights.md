# Factor `4c46ea60` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`718dc329`; explore=`c1e2d7ac`; inspirations=`2f52a0ce`, `55a45986`

## Why this mutation
I am introducing a liquidity-conditioned gate using turnover to suppress signals during illiquid periods and increasing the signal persistence (EMA window) to address excessive turnover costs. This combination of structural liquidity filtering and smoothing addresses the harmful high turnover identified in lineage metrics.

## Insights used
- strategy_mutation [beneficial] [high]: High signal turnover (65.3) is heavily penalizing fitness (turnover_reg: 0.163). Mutation should increase DECAYLINEAR windows or add TS_MEAN to smooth signals for lower turnover and better rank autocorrelation.
- mechanism_design [beneficial] [medium]: Introduce a liquidity-conditioned gate using 'turnover' (volume/shares) to suppress signals during periods of extreme illiquidity, which currently harms the selection_pnl.
- policy_bias_optimization [beneficial] [medium]: RankIC (0.0094) is low, indicating weak predictive power. Introduce a cross-sectional interaction by multiplying the signal by the stock's relative turnover ratio to filter for higher conviction, higher liquidity names.

## Concrete changes from the parent
1. **Implemented a liquidity-gating mechanism by scaling the raw signal by relative turnover ratio (ratio of current volume to 60-bar median).** — This filters for high-conviction, liquid names where the price signal is more reliable, reducing the impact of low-liquidity noise that often hurts selection performance.
2. **Increased signal smoothing horizon using an EMA window of 120 bars.** — Extending the smoothing horizon directly reduces daily signal churn and alignment with the goal of lowering turnover costs to within the penalty threshold of 10x annual.

