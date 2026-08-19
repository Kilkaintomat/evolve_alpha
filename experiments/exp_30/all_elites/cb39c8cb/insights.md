# Factor `cb39c8cb` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`dc22626e`; explore=`ae5329f3`; inspirations=`88a25a35`, `0ae380cc`

## Why this mutation
The current VWAP-deviation strategy is failing due to poor RankIC and excessive turnover. I am introducing a market-neutral idiosyncratic momentum mechanism combined with an overnight gap microstructure reversal, scaled by liquidity to prioritize high-conviction trades.

## Insights used
- The signal has near-zero RankIC (-0.0007) and extreme turnover (399.7). The current mean-reversion mechanism is ineffective; shift from price-vwap deviation to volume-weighted momentum or overnight gap dynamics.
- Introduce a liquidity-conditioned mechanism (e.g., Amihud illiquidity or turnover-scaled signals). The current strategy ignores trade-cost impact, leading to poor net PnL (-0.3945).
- Explore 'overnight' vs 'intraday' decomposition. Current total-return signal is noisy. Separating (open-close) vs (close-open) returns often captures distinct microstructure anomalies.

## Concrete changes from the parent
1. **Replaced price-based deviation signals with beta-residual momentum and overnight gap reversal.** — This shift moves from potentially noisy microstructure deviations to established return anomalies that are more aligned with the target beta-residual forward return.
2. **Implemented liquidity-based scaling using volume relative to median turnover.** — By scaling the signal strength by relative liquidity, we focus on assets where the signal is likely to be reliably executed, reducing slippage impact.
3. **Introduced a 20-bar EMA for signal stability and responsiveness.** — The previous 60-bar DECAYLINEAR smoothing was too rigid. A 20-bar EMA balances responsiveness to new information with the need to control turnover costs.

