# Factor `3c394f58` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8101589d`; explore=`7f355a96`; inspirations=`d47af0b4`, `2f555fda`

## Why this mutation
Acting on the beneficial turnover and mechanism expansion insights, I decoupled the window lengths for better information horizon diversity and integrated an intraday microstructure component to capture liquidity friction. This approach refines the information content of the alpha while protecting against high-churn signal decay.

## Insights used
- [turnover_optimization]
- [mechanism_expansion]
- [parameter_optimization]

## Concrete changes from the parent
1. **Decoupled window lengths for Corwin-Schultz spread (20-day) and beta-neutralization (40-day) to prevent informational redundancy.** — Using unified 60-day windows created lagged, overlapping signals that dampened the alpha signature; shorter windows capture more recent microstructure dynamics.
2. **Added an intraday volatility dampener using the Parkinson range (high/low) normalized by a slower moving average.** — High-volatility names often degrade Sharpe; conditioning the signal by relative Parkinson range helps filter out excessive noise in the cross-section.
3. **Adjusted the regime filter scaling from 5 to 2 to provide a smoother, non-binary transition.** — Lower scaling prevents the regime filter from acting as a binary switch, allowing for more nuanced exposure adjustments during volatile market regimes.

