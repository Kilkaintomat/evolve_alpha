# Factor `3f6bbff0` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`518b9a42`; explore=`7e1614de`; inspirations=`7163e5d4`, `483aa695`

## Why this mutation
The current factor suffers from excessive signal turnover and low rank autocorrelation due to high-conviction microstructure signals. I am refining the signal by increasing the smoothing windows and implementing a more robust liquidity filter to favor long-term persistent idiosyncratic trends.

## Insights used
- High signal turnover (249.4) severely penalizes fitness (turnover_reg: 0.624). Increase DECAYLINEAR windows for momentum (60) and vol_proxy (40) to 100+ to improve rank autocorrelation and reduce costs.
- The negative Martin ratio (-3.895) indicates inconsistent performance or deep drawdowns. Replace static volatility normalization with a trailing drawdown-aware scaling factor to penalize names with high recent peak-to-trough losses.
- Current signal autocorrelation (0.194) is too low for a long-only book. Prioritize long-term residual momentum signals over microstructure-based reversals to increase stability and satisfy the book's turnover constraints.

## Concrete changes from the parent
1. **Increased decay-smoothing windows for momentum and volatility components to 120 bars.** — Extending the smoothing horizon stabilizes the ranking signals, directly increasing rank autocorrelation and reducing turnover costs for the long-only book.
2. **Introduced a drawdown-aware penalty factor using the relative distance to the 120-bar rolling maximum.** — This penalizes assets in acute drawdowns, potentially improving the Martin ratio and reducing exposure to underperforming momentum names.

