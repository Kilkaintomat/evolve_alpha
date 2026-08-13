# Factor `da9836eb` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`085dacba`; explore=`dd727b0c`; inspirations=`382a06fa`, `d305675e`

## Why this mutation
I am combining the idiosyncratic lead-lag mechanism from Parent 1 with the robust cross-sectional normalization and turnover-reducing smoothing techniques used in Parent 2. By introducing a Parkinson-volatility-based dampener and extending the DECAYLINEAR window, I aim to improve the Martin Ratio and consistency while strictly controlling signal turnover to protect the net PnL.

## Insights used
- [turnover_optimization][beneficial][high]
- [robustness_improvement][beneficial][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Increased signal smoothing window to 90 bars and applied a volatility-based dampener using Parkinson volatility.** — Extending the smoothing window reduces high turnover penalties, while Parkinson volatility scaling protects the factor from inconsistent, high-volatility regimes that previously dragged down the Martin ratio.
2. **Implemented non-linear interaction between idiosyncratic drift and macro regime trends.** — Replacing simple sign multipliers with smoother regime trends reduces churn during market transitions, and ensuring robust cross-sectional rank scaling prevents outliers from dominating the signal.

