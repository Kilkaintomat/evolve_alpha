# Factor `d951ca7e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f5630865`; explore=`7b2d696b`; inspirations=`f0eb12c4`, `1cccc7cf`

## Why this mutation
I am introducing a liquidity-beta interaction feature and reducing the EMA smoothing window to 5 bars to improve signal reactivity and capture microstructure noise more efficiently. This strategy leverages the observed potential for better turnover-adjusted performance by balancing the proven momentum mechanism with new, style-orthogonal liquidity signals.

## Insights used
- mechanism_expansion
- threshold_tuning
- turnover_optimization

## Concrete changes from the parent
1. **Introduced a liquidity-beta interaction: calculated the correlation between stock-level turnover and market-wide turnover shocks (using 60-day rolling correlation).** — This mechanism captures how a stock's liquidity responds to market-wide stress, providing an orthogonal signal source that diversifies the style_max_corr and taps into microstructure-based alpha.
2. **Reduced EMA smoothing window from 10 to 5 bars and shortened the microstructure spread_proxy window from 20 to 10 bars.** — These changes improve signal reactivity, allowing the factor to capture short-term microstructure noise before it is fully reflected in prices, effectively reducing the lag that previously hampered autocorrelation metrics.

