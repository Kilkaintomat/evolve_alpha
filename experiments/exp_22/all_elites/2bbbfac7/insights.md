# Factor `2bbbfac7` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`05e6332a`; explore=`3d54fa63`; inspirations=`d7b8784c`, `94a3a675`

## Why this mutation
The current factor suffers from high turnover and sensitivity to noise. By replacing the simple EMA momentum with a residual-based return component and introducing a Corwin-Schultz spread estimator for liquidity conditioning, we reduce style correlation and improve signal quality.

## Insights used
- [turnover_regularization][beneficial][high]
- [new_mechanism][beneficial][high]
- [performance_bottleneck][harmful][high]

## Concrete changes from the parent
1. **Replaced simple return momentum with beta-residualized returns and added a Corwin-Schultz spread estimator for liquidity conditioning.** — Residualizing returns isolates stock-specific alpha from market beta, while the Corwin-Schultz spread provides a robust microstructure measure of liquidity friction, helping the factor avoid illiquid, high-spread names.
2. **Reduced smoothing window and applied RANK normalization.** — Shortening the window to 10 days increases signal responsiveness to recent regimes, while ranking the output before smoothing ensures stable cross-sectional weights and reduces turnover.

