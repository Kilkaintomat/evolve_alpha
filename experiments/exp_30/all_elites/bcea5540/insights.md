# Factor `bcea5540` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`dc22626e`; explore=`ae5329f3`; inspirations=`88a25a35`, `c175950c`

## Why this mutation
The previous mechanism suffered from excessive smoothing and misalignment with beta-residual targets. I replaced the Parkinson-vol normalized VWAP deviation with a beta-residual return momentum combined with a liquidity-aware overnight gap reversal to better align with market-neutral targets and improve responsiveness.

## Insights used
- [strategy_mutation][harmful][high]: The signal has near-zero RankIC (-0.0007) and extreme turnover (399.7). The current mean-reversion mechanism is ineffective; shift from price-vwap deviation to volume-weighted momentum or overnight gap dynamics.
- [strategy_mutation][beneficial][high]: The model uses raw prices in vwap_dev. Switch to returns-based residuals (e.g., ret - mkt_ret * beta) to align with the beta-residual forward return target.
- [strategy_mutation][beneficial][medium]: Introduce a liquidity-conditioned mechanism (e.g., Amihud illiquidity or turnover-scaled signals).

## Concrete changes from the parent
1. **Replaced the VWAP-deviation mean-reversion with a beta-residual return momentum signal scaled by relative volume.** — Beta-residual returns directly target the objective function, and volume-scaling (liquidity tilting) ensures capital is deployed in names where execution is cost-effective, improving net PnL.
2. **Incorporated an overnight gap reversal component with volatility-based scaling.** — Overnight gaps often reflect liquidity imbalances at the open; scaling by recent volatility ensures that we only trade gaps that are statistically significant relative to recent noise.

