# Factor `d6cf3de8` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c3c0e53e`; explore=`c60b8228`; inspirations=`6b0a8eb3`, `342929e0`

## Why this mutation
I am introducing a dynamic Amihud liquidity threshold based on a 252-day trailing percentile to improve adaptation to market-wide volatility regimes, replacing the static sigmoid gate. Additionally, I am replacing the simple 60-day residual momentum with a turnover-weighted liquidity-beta interaction to reduce style correlations and style_max_corr, which currently sits at a high 0.744.

## Insights used
- [strategy_mutation][beneficial][high]
- [strategy_mutation][beneficial][medium]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Replaced static liquidity gating with a dynamic, percentile-based thresholding of Amihud-relative metrics.** — This allows the factor to adapt to evolving market-wide liquidity regimes, preventing the signal from being suppressed or over-weighted during periods of changing market depth.
2. **Introduced a turnover-weighted liquidity-beta interaction to augment residual momentum.** — By interacting momentum with liquidity-sensitivity, we differentiate the signal from crowded style-momentum clones, thereby reducing style_max_corr and improving unique alpha generation.

