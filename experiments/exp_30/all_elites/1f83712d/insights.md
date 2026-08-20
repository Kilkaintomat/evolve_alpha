# Factor `1f83712d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`dc22626e`; explore=`ae5329f3`; inspirations=`88a25a35`, `64c94fd4`

## Why this mutation
I am introducing an Amihud illiquidity-conditioned momentum mechanism to address the poor net PnL and high turnover identified in Parent 2. By combining a beta-residual trend with a liquidity-scaled penalty, the factor targets idiosyncratic momentum while avoiding illiquid, high-cost names.

## Insights used
- [strategy_mutation][beneficial][high]: The model uses raw prices in vwap_dev. Switch to returns-based residuals (e.g., ret - mkt_ret * beta) to align with the beta-residual forward return target.
- [strategy_mutation][beneficial][medium]: Introduce a liquidity-conditioned mechanism (e.g., Amihud illiquidity or turnover-scaled signals). The current strategy ignores trade-cost impact, leading to poor net PnL (-0.3945).
- [strategy_mutation][harmful][high]: The signal has near-zero RankIC (-0.0007) and extreme turnover (399.7). The current mean-reversion mechanism is ineffective; shift from price-vwap deviation to volume-weighted momentum or overnight gap dynamics.

## Concrete changes from the parent
1. **Replaced Price-VWAP mean reversion with Beta-Residual Momentum scaled by Amihud Illiquidity.** — The previous mean reversion was noisy and high-turnover. Shifting to residual momentum aligns with the target return metric, while the Amihud penalty discourages trading names with high slippage costs, directly improving net PnL.
2. **Implemented a 15-bar EMA for momentum smoothing.** — Replacing the 60-bar DECAYLINEAR with a 15-bar EMA reduces lag and excessive rigidity, balancing responsiveness with turnover control.

