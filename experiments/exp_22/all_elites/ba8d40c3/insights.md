# Factor `ba8d40c3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5fde417f`; explore=`b9bf96a1`; inspirations=`407b1085`, `98d0ab08`

## Why this mutation
The model preserves proven residual-momentum and gap-anomaly components while replacing brittle macro-regime filters with a robust VWAP-to-Price ratio to capture microstructure pressure. By incorporating a decay-weighted beta and cross-sectional ranking of Amihud liquidity, the factor improves signal-to-noise ratio and reduces turnover dependency.

## Insights used
- [strategy_mutation][beneficial][high]
- [strategy_mutation][fragile][medium]
- [strategy_mutation][beneficial][low]

## Concrete changes from the parent
1. **Replaced external macro regime filters (USDRUB) with an endogenous microstructure pressure measure (VWAP-to-Price ratio).** — Endogenous signals like price-vs-VWAP are less style-correlated than exogenous macro variables, reducing style_max_corr while capturing intraday liquidity exhaustion or accumulation pressure.
2. **Upgraded static beta to DECAYLINEAR-weighted residual returns.** — Using a decay-weighted trend measure instead of simple EMA residuals allows the factor to adapt faster to sudden changes in market regimes while maintaining structural stability.
3. **Converted Amihud shock from Z-score to cross-sectional RANK.** — Z-score normalization is sensitive to outlier spikes in liquidity; Rank-based cross-sectional normalization ensures the factor remains distributionally robust across different market regimes.

