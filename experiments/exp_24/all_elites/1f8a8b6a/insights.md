# Factor `1f8a8b6a` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`83dd1329`; explore=`e1cb71b4`; inspirations=`82651b54`, `a8d511ad`

## Why this mutation
I am combining microstructure-based momentum with a liquidity-beta component to lower style_max_corr and improve Martin_recency. I introduced a more reactive regime filter to address the identified volatility instability.

## Insights used
- [regime_filter][beneficial][high]
- [strategy_mutation][beneficial][medium]
- [liquidity_microstructure][rigid][medium]

## Concrete changes from the parent
1. **Replaced slow Corwin-Schultz 20-bar mean with a 5-bar reactive window.** — Microstructure frictions like bid-ask spread proxies fluctuate rapidly; a 5-bar window captures regime shifts in liquidity more effectively than a 20-bar average.
2. **Added a liquidity-beta component based on the correlation of turnover to market returns.** — Stocks that show high turnover-market beta tend to be high-conviction momentum participants; adding this as a feature reduces correlation with simple residual momentum.
3. **Refined the regime mask from a hard tanh mapping to a smoothed z-score thresholding.** — Hard tanh mappings can cause signal discontinuities during volatile periods; smoothing the mask improves Martin_recency by ensuring more stable capital deployment.

