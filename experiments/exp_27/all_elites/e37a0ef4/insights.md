# Factor `e37a0ef4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`66b3c91b`; explore=`6f4c00a1`; inspirations=`c07c3c56`, `61076f89`

## Why this mutation
I am introducing a volatility-normalized microstructure interaction that preserves the successful flow-gap mechanism while applying a adaptive turnover-reduction technique. By replacing simple normalization with a rank-based vol-adjustment and extending the smoothing window, I aim to maintain signal persistence while lowering the turnover regularizer penalty and style correlation.

## Insights used
- turnover_optimization
- volatility_scaling
- new_mechanism_search

## Concrete changes from the parent
1. **Implemented adaptive rank-based volatility scaling for signal inputs.** — Replacing static Parkinson normalization with rank-transformed volatility ensures that signal magnitude remains bounded regardless of regime, preventing extreme vol-days from distorting the cross-sectional distribution.
2. **Increased signal smoothing to 63-bar DECAYLINEAR.** — Extending the decay window to a quarterly horizon aligns alpha persistence with institutional rebalancing cycles, targeting the reduction of turnover churn and its associated regularizer penalty.
3. **Introduced a non-linear interaction between intraday pressure and gap sign.** — Conditioning the intraday price-to-vwap pressure by the sign of the overnight gap captures regime-specific mean-reversion, reducing noise and improving signal relevance.

